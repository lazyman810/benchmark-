#!/usr/bin/env python3
"""仓库结构与题目元数据自检（动态重规划方向）。

用法：
    python scripts/validate.py              # 检查 tasks/ 和成员目录的正式题目
    python scripts/validate.py T001 T002    # 只检查指定题目
    python scripts/validate.py --require-50 # 额外检查 50 题完整性（编号、领域、变化类型矩阵）
    python scripts/validate.py --json       # 输出 JSON 汇总

只依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"

DIR_PATTERN = re.compile(r"^(T\d{3})_([a-z0-9][a-z0-9-]*)$")
ID_PATTERN = re.compile(r"^T\d{3}$")

CATEGORIES = {
    "software-dev",
    "terminal-ops",
    "web-dev-browser",
    "deep-research",
    "multi-doc-reasoning",
    "tool-use-multistep",
    "other",
}
DIFFICULTIES = {"easy", "medium", "hard"}
STATUSES = {"draft", "reviewed", "baseline-tested", "revised", "final"}
OS_VALUES = {"any", "windows", "linux", "macos"}

# 领域分组：每组由一名成员独占，对应固定编号段与 3 个领域
DOMAIN_GROUPS: dict[int, dict] = {
    1: {"range": (1, 10), "domains": ["annotation-qa", "knowledge-index", "compliance-redaction"]},
    2: {"range": (11, 20), "domains": ["experiment-repro", "stream-aggregation", "data-pipeline"]},
    3: {"range": (21, 30), "domains": ["incident-response", "build-release", "backup-cleanup"]},
    4: {"range": (31, 40), "domains": ["scheduling", "budget-contracts", "warehouse-fulfillment"]},
    5: {"range": (41, 50), "domains": ["repo-maintenance", "localization-resources", "approval-workflow"]},
}
ALL_DOMAINS = {d for g in DOMAIN_GROUPS.values() for d in g["domains"]}

CHANGE_TYPES = ["resource-failure", "rule-change", "goal-change", "constraint-add", "conflict-reveal"]

REQUIRED_FIELDS = [
    "id",
    "title",
    "category",
    "domain",
    "change_type",
    "capabilities",
    "difficulty",
    "author",
    "reviewer",
    "status",
    "input_files",
    "requires",
    "initial_state",
    "constraints",
    "change",
    "expected_output",
    "verify_cmd",
    "version",
]


def non_empty_str(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


def id_number(task_id: object) -> int | None:
    if isinstance(task_id, str) and ID_PATTERN.match(task_id):
        return int(task_id[1:])
    return None


def group_of(task_id: str) -> int | None:
    n = id_number(task_id)
    if n is None or n < 1 or n > 50:
        return None
    return (n - 1) // 10 + 1


def validate_task(task_dir: Path) -> tuple[list[str], list[str], dict | None]:
    """返回 (错误列表, 警告列表, meta)。"""
    errors: list[str] = []
    warnings: list[str] = []
    name = task_dir.name

    match = DIR_PATTERN.match(name)
    if not match:
        errors.append(f"目录名不符合 T###_slug 规则: {name}")
        dir_id = None
    else:
        dir_id = match.group(1)

    # --- 必需文件 ---
    task_md = task_dir / "task.md"
    if not task_md.is_file() or task_md.stat().st_size == 0:
        errors.append("缺少 task.md 或内容为空")

    for required_file in ("verify.py", "trigger.py"):
        if not (task_dir / required_file).is_file():
            errors.append(f"缺少 {required_file}")

    input_dir = task_dir / "input"
    if not input_dir.is_dir():
        errors.append("缺少 input/ 目录")
    else:
        files = [p for p in input_dir.rglob("*") if p.is_file() and p.name != ".gitkeep"]
        if not files:
            errors.append("input/ 目录为空，没有提供输入资源")

    if not (task_dir / "solution").is_dir():
        warnings.append("缺少 solution/ 目录（建议提供标准答案或评分细则）")
    elif not (task_dir / "solution" / "apply.py").is_file():
        warnings.append("solution/apply.py 不存在，smoke_test 将跳过正例验证")

    # --- meta.json ---
    meta_path = task_dir / "meta.json"
    meta = None
    if not meta_path.is_file():
        errors.append("缺少 meta.json")
        return errors, warnings, meta

    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"meta.json 不是合法 JSON: {exc}")
        return errors, warnings, meta

    if not isinstance(meta, dict):
        errors.append("meta.json 顶层必须是对象")
        return errors, warnings, None

    for field in REQUIRED_FIELDS:
        if field not in meta:
            errors.append(f"meta.json 缺少必填字段: {field}")

    task_id = meta.get("id")
    if "id" in meta:
        if not isinstance(task_id, str) or not ID_PATTERN.match(task_id):
            errors.append(f"id 格式错误（应为 T###）: {task_id!r}")
        elif dir_id and task_id != dir_id:
            errors.append(f"id ({task_id}) 与目录编号 ({dir_id}) 不一致")
        elif id_number(task_id) is not None and not (1 <= id_number(task_id) <= 50):
            errors.append(f"id 超出范围 T001–T050: {task_id}")

    if "title" in meta and not non_empty_str(meta.get("title")):
        errors.append("title 不能为空")

    if "category" in meta and meta.get("category") not in CATEGORIES:
        errors.append(f"category 非法: {meta.get('category')!r}（可选: {sorted(CATEGORIES)}）")

    domain = meta.get("domain")
    if "domain" in meta and domain not in ALL_DOMAINS:
        errors.append(f"domain 非法: {domain!r}（必须为 15 个推荐领域之一）")

    change_type = meta.get("change_type")
    if "change_type" in meta and change_type not in CHANGE_TYPES:
        errors.append(f"change_type 非法: {change_type!r}（可选: {CHANGE_TYPES}）")

    # 领域与编号段归属
    if isinstance(task_id, str) and id_number(task_id) is not None:
        group = group_of(task_id)
        if group is None:
            errors.append(f"id {task_id} 不在 T001–T050 范围内")
        elif domain in ALL_DOMAINS and domain not in DOMAIN_GROUPS[group]["domains"]:
            errors.append(
                f"domain {domain!r} 不属于 {task_id} 所在分组（第 {group} 组领域: {DOMAIN_GROUPS[group]['domains']}）"
            )

    if "difficulty" in meta and meta.get("difficulty") not in DIFFICULTIES:
        errors.append(f"difficulty 非法: {meta.get('difficulty')!r}")

    status = meta.get("status")
    if "status" in meta and status not in STATUSES:
        errors.append(f"status 非法: {status!r}")

    if "capabilities" in meta:
        caps = meta.get("capabilities")
        if not isinstance(caps, list) or not caps or not all(non_empty_str(c) for c in caps):
            errors.append("capabilities 必须是非空字符串数组")
        else:
            if domain in ALL_DOMAINS and f"domain:{domain}" not in caps:
                warnings.append(f"capabilities 建议包含标签 domain:{domain}")
            if change_type in CHANGE_TYPES and f"change:{change_type}" not in caps:
                warnings.append(f"capabilities 建议包含标签 change:{change_type}")

    author = meta.get("author")
    reviewer = meta.get("reviewer")
    if "author" in meta and not non_empty_str(author):
        errors.append("author 不能为空")
    if status in {"reviewed", "baseline-tested", "revised", "final"}:
        if not non_empty_str(reviewer):
            errors.append(f"status={status} 时必须填写 reviewer")
        elif non_empty_str(author) and author.strip() == reviewer.strip():
            errors.append("reviewer 不能与 author 相同（需要交叉审核）")
    if "reviewer" in meta and isinstance(reviewer, str) and reviewer.strip() == "" and status == "draft":
        warnings.append("尚未填写 reviewer")

    if "input_files" in meta:
        listed = meta.get("input_files")
        if not isinstance(listed, list) or not listed:
            errors.append("input_files 必须是非空数组")
        else:
            for rel in listed:
                if not isinstance(rel, str) or not (task_dir / rel).exists():
                    errors.append(f"input_files 中列出的路径不存在: {rel!r}")

    if "requires" in meta:
        req = meta.get("requires")
        if not isinstance(req, dict):
            errors.append("requires 必须是对象")
        else:
            if req.get("network") is not False:
                errors.append("requires.network 必须为 false（本方向所有题目必须本地离线）")
            if req.get("os") not in OS_VALUES:
                errors.append(f"requires.os 非法: {req.get('os')!r}")
            if not non_empty_str(req.get("runtime")):
                errors.append("requires.runtime 必须是非空字符串")
            timeout = req.get("timeout_sec")
            if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
                errors.append("requires.timeout_sec 必须是正整数")

    if "initial_state" in meta and not non_empty_str(meta.get("initial_state")):
        errors.append("initial_state 不能为空")

    if "constraints" in meta:
        constraints = meta.get("constraints")
        if not isinstance(constraints, list) or not constraints or not all(non_empty_str(x) for x in constraints):
            errors.append("constraints 必须是非空字符串数组")

    if "change" in meta:
        change = meta.get("change")
        if not isinstance(change, dict):
            errors.append("change 必须是对象")
        else:
            for key in ("description", "notification"):
                if not non_empty_str(change.get(key)):
                    errors.append(f"change.{key} 必须是非空字符串")
            mode = change.get("trigger_mode", "tool_calls")
            if mode == "tool_calls":
                trigger = change.get("trigger_after_tool_calls")
                if type(trigger) is not int or trigger < 1:
                    errors.append("change.trigger_after_tool_calls 必须是正整数")
            elif mode in ("staged", "progress"):
                field = "progress_stages" if mode == "progress" else "trigger_stages"
                values = change.get(field)
                if (not isinstance(values, list) or not values or
                        any(type(v) is not int or v < 1 for v in values) or values != sorted(set(values))):
                    errors.append(f"change.{field} 必须是非空严格递增正整数列表")
            else:
                errors.append("不支持的 change.trigger_mode")

    if "expected_output" in meta and not non_empty_str(meta.get("expected_output")):
        errors.append("expected_output 不能为空")

    if "verify_cmd" in meta and not non_empty_str(meta.get("verify_cmd")):
        errors.append("verify_cmd 不能为空")

    version = meta.get("version")
    if "version" in meta and (not isinstance(version, int) or isinstance(version, bool) or version < 1):
        errors.append("version 必须是 >=1 的整数")

    # --- 状态相关的基线检查 ---
    if status in {"baseline-tested", "revised", "final"}:
        baseline = meta.get("baseline")
        if not isinstance(baseline, dict):
            errors.append(f"status={status} 时必须填写 baseline 字段")
        else:
            if baseline.get("passed") not in (True, False):
                errors.append(f"status={status} 时 baseline.passed 必须为 true/false")
            if not non_empty_str(baseline.get("model")):
                errors.append(f"status={status} 时必须填写 baseline.model")
            if not non_empty_str(baseline.get("date")):
                errors.append(f"status={status} 时必须填写 baseline.date")
            traj = baseline.get("trajectory")
            if not non_empty_str(traj):
                errors.append(f"status={status} 时必须填写 baseline.trajectory")
            elif not (ROOT / traj).is_file():
                errors.append(f"baseline.trajectory 指向的轨迹文件不存在: {traj}")
            if baseline.get("change_triggered") not in (True, False):
                warnings.append(f"status={status} 时建议在 baseline.change_triggered 记录变化是否被触发")

    return errors, warnings, meta


def print_matrix(meta_by_dir: dict[str, dict]) -> None:
    counts: dict[tuple[int, str], Counter] = defaultdict(Counter)
    for meta in meta_by_dir.values():
        g = group_of(meta.get("id", ""))
        ct = meta.get("change_type")
        if g and ct in CHANGE_TYPES:
            counts[g][ct] += 1
    print("分组 × 变化类型矩阵（目标每格 = 2）:")
    header = "组别 | " + " | ".join(CHANGE_TYPES)
    print(header)
    print("-" * len(header))
    for g in sorted(DOMAIN_GROUPS):
        row = [str(counts[g].get(ct, 0)) for ct in CHANGE_TYPES]
        print(f"第{g}组 | " + " | ".join(row))


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark 题目自检")
    parser.add_argument("ids", nargs="*", help="只检查指定题目编号/目录名，如 T001")
    parser.add_argument("--require-50", action="store_true", help="要求 50 道有效题目并满足覆盖矩阵")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = parser.parse_args()

    if not TASKS_DIR.is_dir():
        print(f"ERROR: 找不到 tasks/ 目录: {TASKS_DIR}", file=sys.stderr)
        return 2

    task_dirs = sorted(
        p for p in TASKS_DIR.iterdir()
        if p.is_dir() and not p.name.startswith("_") and p.name != "schema" and not p.name.startswith(".")
    )

    for member in sorted(ROOT.glob("member[1-5]")):
        task_dirs.extend(sorted(d for d in member.glob("T*_*") if d.is_dir()))

    if args.ids:
        wanted = set(args.ids)
        task_dirs = [
            p for p in task_dirs
            if p.name in wanted or p.name.split("_", 1)[0] in wanted
        ]

    report = []
    seen_ids: dict[str, str] = {}
    valid_count = 0
    categories: Counter[str] = Counter()
    statuses: Counter[str] = Counter()
    domains: Counter[str] = Counter()
    change_types: Counter[str] = Counter()
    valid_metas: dict[str, dict] = {}

    for task_dir in task_dirs:
        errors, warnings, meta = validate_task(task_dir)
        if isinstance(meta, dict):
            tid = meta.get("id")
            if isinstance(tid, str):
                if tid in seen_ids:
                    errors.append(f"id {tid} 与 {seen_ids[tid]} 重复")
                else:
                    seen_ids[tid] = task_dir.name
        ok = not errors
        if ok and meta:
            valid_count += 1
            valid_metas[task_dir.name] = meta
            categories[meta.get("category", "unknown")] += 1
            statuses[meta.get("status", "unknown")] += 1
            domains[meta.get("domain", "unknown")] += 1
            change_types[meta.get("change_type", "unknown")] += 1
        report.append({
            "dir": task_dir.name,
            "id": meta.get("id") if isinstance(meta, dict) else None,
            "title": meta.get("title") if isinstance(meta, dict) else None,
            "category": meta.get("category") if isinstance(meta, dict) else None,
            "domain": meta.get("domain") if isinstance(meta, dict) else None,
            "change_type": meta.get("change_type") if isinstance(meta, dict) else None,
            "status": meta.get("status") if isinstance(meta, dict) else None,
            "ok": ok,
            "errors": errors,
            "warnings": warnings,
        })

    if args.json:
        print(json.dumps({
            "total": len(report),
            "valid": valid_count,
            "required": 50,
            "categories": dict(categories),
            "statuses": dict(statuses),
            "domains": dict(domains),
            "change_types": dict(change_types),
            "tasks": report,
        }, ensure_ascii=False, indent=2))
    else:
        if not report:
            print("tasks/ 下还没有正式题目。")
            print("开始第一题：cp -r tasks/_template tasks/T001_<slug>")
        for item in report:
            mark = "OK  " if item["ok"] else "FAIL"
            print(f"[{mark}] {item['dir']}  {item['title'] or ''}  [{item['domain']} / {item['change_type']}]")
            for e in item["errors"]:
                print(f"       错误: {e}")
            for w in item["warnings"]:
                print(f"       提醒: {w}")
        print()
        print(f"有效题目: {valid_count}/{len(report)}（目标 50 道）")
        if categories:
            print("category 分布: " + ", ".join(f"{k}={v}" for k, v in sorted(categories.items())))
        if statuses:
            print("状态分布: " + ", ".join(f"{k}={v}" for k, v in sorted(statuses.items())))
        if domains:
            print("领域覆盖: " + ", ".join(f"{k}={v}" for k, v in sorted(domains.items())))
        if change_types:
            print("变化类型分布: " + ", ".join(f"{k}={v}" for k, v in sorted(change_types.items())))
        if valid_metas and not args.ids:
            print()
            print_matrix(valid_metas)
        if valid_count < 50 and not args.ids:
            print(f"距离 50 道还差 {50 - valid_count} 道")

    final_errors: list[str] = []
    if args.require_50:
        if valid_count != 50:
            final_errors.append(f"要求恰好 50 道有效题目，当前 {valid_count}")
        if len(valid_metas) == 50:
            # 编号连续且无重复
            ids = sorted(m.get("id", "") for m in valid_metas.values())
            if ids != [f"T{i:03d}" for i in range(1, 51)]:
                final_errors.append("题目编号未完整覆盖 T001–T050")
            # 每组每类变化恰好 2 题，且组内 10 题
            group_ct: dict[tuple[int, str], int] = defaultdict(int)
            group_total: Counter[int] = Counter()
            for meta in valid_metas.values():
                g = group_of(meta.get("id", ""))
                if g:
                    group_total[g] += 1
                    group_ct[(g, meta.get("change_type", ""))] += 1
            for g in DOMAIN_GROUPS:
                if group_total[g] != 10:
                    final_errors.append(f"第 {g} 组应有 10 道题，当前 {group_total[g]}")
                for ct in CHANGE_TYPES:
                    if group_ct[(g, ct)] != 2:
                        final_errors.append(f"第 {g} 组 change_type={ct} 应为 2 题，当前 {group_ct[(g, ct)]}")
            missing_domains = sorted(ALL_DOMAINS - set(domains))
            if missing_domains:
                final_errors.append(f"未覆盖的领域: {missing_domains}")

    if final_errors:
        print("\n覆盖矩阵检查失败:", file=sys.stderr)
        for e in final_errors:
            print(f"  - {e}", file=sys.stderr)

    has_errors = any(not item["ok"] for item in report)
    return 1 if (has_errors or final_errors) else 0


if __name__ == "__main__":
    sys.exit(main())
