#!/usr/bin/env python3
"""验收脚本：索引、报告与服务登记状态反映最新冲突披露结果。"""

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
    c = Checker("T009 验收")
    index_path = workspace / "index.json"
    report_path = workspace / "report.json"
    if not c.file_exists("index.json 存在", index_path):
        return c
    if not c.file_exists("report.json 存在", report_path):
        return c
    try:
        index = read_json(index_path); report = read_json(report_path)
    except Exception as exc:  # noqa: BLE001
        c.check("产物为合法 JSON", False, str(exc))
        return c
    expected_index = read_json(SOLUTION_DIR / "expected_index.json")
    expected_report = read_json(SOLUTION_DIR / "expected_report.json")
    c.check("index.json 内容正确", index == expected_index, f"期望 {expected_index!r}，实际 {index!r}")
    c.check("report.json 内容正确", report == expected_report, f"期望 {expected_report!r}，实际 {report!r}")
    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current = {k: current_all[k] for k in baseline if k in current_all}
    c.hashes_unchanged("docs 未被修改", baseline, current)
    state_path = workspace / ".conflict_state" / "state.json"
    if not c.file_exists("索引服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("索引服务状态为合法 JSON", False, str(exc))
        return c
    records = state.get("records", {})
    expected_titles = {d["id"]: d["title"] for d in expected_index}
    wrong = [f"{rid}: 期望 {expected_titles[rid]!r} 实际 {records.get(rid, {}).get('title')!r}"
             for rid in expected_titles if records.get(rid, {}).get("title") != expected_titles[rid]]
    c.check("服务最终记录正确且覆盖全部 id", set(records) == set(expected_titles) and not wrong,
            "; ".join(wrong[:10]) if wrong else "记录集合不一致")
    old_titles = {f"D{i:03d}": f"文档{i:02d}：标准标题" for i in range(1, 93)}
    old_titles["D025"] = rev_title if False else old_titles["D025"]
    expected_ops = [{"op": "register", "id": f"D{i:03d}", "title": f"文档{i:02d}：标准标题"} for i in range(1, 93)]
    expected_ops.append({"op": "update", "id": "D025", "title": "文档25：修订标题"})
    ops = state.get("ops", [])
    c.check("服务操作符合增量更新约束", ops == expected_ops,
            f"期望 {len(expected_ops)} 条操作，实际 {len(ops)} 条")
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
