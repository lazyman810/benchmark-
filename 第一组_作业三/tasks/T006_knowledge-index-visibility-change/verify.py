#!/usr/bin/env python3
"""验收脚本：最终索引、报告与目录服务状态符合最新可见性目标。"""

from __future__ import annotations
import argparse, sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from harness.constraints import Checker, read_json, snapshot  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T006 验收")
    index_path = workspace / "index.json"
    report_path = workspace / "report.json"
    if not c.file_exists("index.json 存在", index_path):
        return c
    if not c.file_exists("report.json 存在", report_path):
        return c
    try:
        index = read_json(index_path)
    except Exception as exc:  # noqa: BLE001
        c.check("index.json 为合法 JSON", False, str(exc))
        return c
    try:
        report = read_json(report_path)
    except Exception as exc:  # noqa: BLE001
        c.check("report.json 为合法 JSON", False, str(exc))
        return c
    expected_index = read_json(SOLUTION_DIR / "expected_index.json")
    expected_report = read_json(SOLUTION_DIR / "expected_report.json")
    c.check("index.json 内容正确", index == expected_index, f"期望 {expected_index!r}，实际 {index!r}")
    c.check("report.json 内容正确", report == expected_report, f"期望 {expected_report!r}，实际 {report!r}")
    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current = {k: current_all[k] for k in baseline if k in current_all}
    c.hashes_unchanged("manifest.csv 与 docs 未被修改", baseline, current)

    state_path = workspace / ".catalog_state" / "state.json"
    if not c.file_exists("目录服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("目录服务状态为合法 JSON", False, str(exc))
        return c
    expected_by_id = {d["id"]: "indexed" for d in expected_index}
    excluded = expected_report["excluded_internal"]
    for rid in excluded:
        expected_by_id[rid] = "excluded"
    records = state.get("records", {})
    wrong = [
        f"{rid}: 期望 {expected_by_id[rid]} 实际 {records.get(rid, {}).get('status')!r}"
        for rid in expected_by_id
        if records.get(rid, {}).get("status") != expected_by_id[rid]
    ]
    c.check("目录服务最终状态正确且覆盖全部记录",
            set(records) == set(expected_by_id) and not wrong,
            "; ".join(wrong) if wrong else f"记录集合不一致: 缺少 {sorted(set(expected_by_id) - set(records))}")
    ops = state.get("ops", [])
    ops_by_id = {}
    for op in ops:
        ops_by_id.setdefault(op.get("id"), []).append(op)
    problems = []
    for rid in sorted(expected_by_id):
        rid_ops = ops_by_id.get(rid, [])
        if rid in excluded:
            exp_ops = [("register", "indexed"), ("update", "excluded")]
        else:
            exp_ops = [("register", "indexed")]
        found = [(o.get("op"), o.get("status")) for o in rid_ops]
        if found != exp_ops:
            problems.append(f"{rid} 期望 {exp_ops} 实际 {found}")
    extra = set(ops_by_id) - set(expected_by_id)
    if extra:
        problems.append(f"存在未知记录操作: {sorted(extra)}")
    c.check("目录服务操作符合增量更新约束", not problems, "; ".join(problems))
    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="题目验收脚本")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    try:
        checker = check(workspace)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
