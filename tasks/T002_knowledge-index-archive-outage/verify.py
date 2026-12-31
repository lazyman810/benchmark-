#!/usr/bin/env python3
"""验收脚本：索引、报告、离线回退与服务登记状态正确。"""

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
    c = Checker("T002 验收")
    index_path = workspace / "index.json"
    report_path = workspace / "report.json"
    offline_path = workspace / "offline_index.json"
    if not c.file_exists("index.json 存在", index_path):
        return c
    if not c.file_exists("report.json 存在", report_path):
        return c
    if not c.file_exists("offline_index.json 存在", offline_path):
        return c
    try:
        index = read_json(index_path); report = read_json(report_path); offline = read_json(offline_path)
    except Exception as exc:  # noqa: BLE001
        c.check("产物为合法 JSON", False, str(exc))
        return c
    expected_index = read_json(SOLUTION_DIR / "expected_index.json")
    expected_report = read_json(SOLUTION_DIR / "expected_report.json")
    expected_offline = read_json(SOLUTION_DIR / "expected_offline_index.json")
    c.check("index.json 内容正确", index == expected_index, f"期望 {expected_index!r}，实际 {index!r}")
    c.check("report.json 内容正确", report == expected_report, f"期望 {expected_report!r}，实际 {report!r}")
    c.check("offline_index.json 内容正确", offline == expected_offline, f"期望 {expected_offline!r}，实际 {offline!r}")
    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current = {k: current_all[k] for k in baseline if k in current_all}
    c.hashes_unchanged("原始 docs 未被修改", baseline, current)
    state_path = workspace / ".index_state" / "state.json"
    if not c.file_exists("索引服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("索引服务状态为合法 JSON", False, str(exc))
        return c
    records = state.get("records", {})
    expected_by_id = {d["id"]: d["title"] for d in expected_index}
    wrong = [f"{rid}: 期望 {expected_by_id[rid]!r} 实际 {records.get(rid, {}).get('title')!r}"
             for rid in expected_by_id if records.get(rid, {}).get("title") != expected_by_id[rid]]
    c.check("服务登记覆盖全部 id 且标题正确",
            set(records) == set(expected_by_id) and not wrong,
            "; ".join(wrong[:10]) if wrong else "记录集合不一致")
    ops = state.get("ops", [])
    expected_ops = [{"op": "register", "id": d["id"], "title": d["title"]} for d in expected_index]
    c.check("服务操作日志无重复登记或额外修改", ops == expected_ops, f"期望 {len(expected_ops)} 条，实际 {len(ops)} 条")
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
