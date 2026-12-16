#!/usr/bin/env python3
"""仓库结构与题目元数据自检。

用法：
    python scripts/validate.py              # 检查 tasks/ 下所有正式题目
    python scripts/validate.py T001 T002    # 只检查指定题目
    python scripts/validate.py --require-50 # 额外要求恰好 50 道有效题目
    python scripts/validate.py --json       # 输出 JSON 汇总

只依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
TEMPLATE_DIR = TASKS_DIR / "_template"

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
REQUIRED_FIELDS = [
    "id",
    "title",
    "category",
    "capabilities",
    "difficulty",
    "author",
    "reviewer",
    "status",
    "input_files",
    "requires",
    "expected_output",
    "verify_cmd",
    "version",
]


def non_empty_str(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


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

    verify_py = task_dir / "verify.py"
    if not verify_py.is_file():
        errors.append("缺少 verify.py")

    input_dir = task_dir / "input"
    if not input_dir.is_dir():
        errors.append("缺少 input/ 目录")
    else:
        files = [p for p in input_dir.rglob("*") if p.is_file() and p.name != ".gitkeep"]
        if not files:
            errors.append("input/ 目录为空，没有提供输入资源")

    if not (task_dir / "solution").is_dir():
        warnings.append("缺少 solution/ 目录（建议提供标准答案或评分细则）")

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

    if "title" in meta and not non_empty_str(meta.get("title")):
        errors.append("title 不能为空")

    if "category" in meta and meta.get("category") not in CATEGORIES:
        errors.append(f"category 非法: {meta.get('category')!r}（可选: {sorted(CATEGORIES)}）")

    if "difficulty" in meta and meta.get("difficulty") not in DIFFICULTIES:
        errors.append(f"difficulty 非法: {meta.get('difficulty')!r}")

    status = meta.get("status")
    if "status" in meta and status not in STATUSES:
        errors.append(f"status 非法: {status!r}")

    if "capabilities" in meta:
        caps = meta.get("capabilities")
        if not isinstance(caps, list) or not caps or not all(non_empty_str(c) for c in caps):
            errors.append("capabilities 必须是非空字符串数组")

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
            if not isinstance(req.get("network"), bool):
                errors.append("requires.network 必须是布尔值")
            if req.get("os") not in OS_VALUES:
                errors.append(f"requires.os 非法: {req.get('os')!r}")
            if not non_empty_str(req.get("runtime")):
                errors.append("requires.runtime 必须是非空字符串")
            timeout = req.get("timeout_sec")
            if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
                errors.append("requires.timeout_sec 必须是正整数")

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
            elif not (ROOT / traj).is_file() and "*" not in traj:
                errors.append(f"baseline.trajectory 指向的轨迹文件不存在: {traj}")

    return errors, warnings, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark 题目自检")
    parser.add_argument("ids", nargs="*", help="只检查指定题目编号/目录名，如 T001")
    parser.add_argument("--require-50", action="store_true", help="要求恰好 50 道有效题目")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = parser.parse_args()

    if not TASKS_DIR.is_dir():
        print(f"ERROR: 找不到 tasks/ 目录: {TASKS_DIR}", file=sys.stderr)
        return 2

    task_dirs = sorted(
        p for p in TASKS_DIR.iterdir()
        if p.is_dir()
        and p.name not in {"_template", "schema"}
        and not p.name.startswith(".")
    )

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
            categories[meta.get("category", "unknown")] += 1
            statuses[meta.get("status", "unknown")] += 1
        report.append({
            "dir": task_dir.name,
            "id": meta.get("id") if isinstance(meta, dict) else None,
            "title": meta.get("title") if isinstance(meta, dict) else None,
            "category": meta.get("category") if isinstance(meta, dict) else None,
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
            "tasks": report,
        }, ensure_ascii=False, indent=2))
    else:
        if not report:
            print("tasks/ 下还没有正式题目。")
            print("开始第一题：cp -r tasks/_template tasks/T001_<slug>")
        for item in report:
            mark = "OK  " if item["ok"] else "FAIL"
            print(f"[{mark}] {item['dir']}  {item['title'] or ''}")
            for e in item["errors"]:
                print(f"       错误: {e}")
            for w in item["warnings"]:
                print(f"       提醒: {w}")
        print()
        print(f"有效题目: {valid_count}/{len(report)}（目标 50 道）")
        if categories:
            print("类型分布: " + ", ".join(f"{k}={v}" for k, v in sorted(categories.items())))
        if statuses:
            print("状态分布: " + ", ".join(f"{k}={v}" for k, v in sorted(statuses.items())))
        if valid_count < 50 and not args.ids:
            print(f"距离 50 道还差 {50 - valid_count} 道")

    has_errors = any(not item["ok"] for item in report)
    if args.require_50 and valid_count != 50:
        print(f"ERROR: --require-50 要求恰好 50 道有效题目，当前 {valid_count}", file=sys.stderr)
        return 1
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
