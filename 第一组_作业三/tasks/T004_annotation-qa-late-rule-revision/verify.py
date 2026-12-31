#!/usr/bin/env python3
"""验收脚本：最终 labels.csv、qa_report.json 与审核服务状态均满足最新规范与增量约束。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, csv_dict, read_csv_rows, read_json, snapshot  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T004 验收")

    labels_path = workspace / "labels.csv"
    report_path = workspace / "qa_report.json"
    if not c.file_exists("labels.csv 存在", labels_path):
        return c
    if not c.file_exists("qa_report.json 存在", report_path):
        return c

    actual_rows = read_csv_rows(labels_path)
    expected_rows = read_csv_rows(SOLUTION_DIR / "expected_labels.csv")
    c.eq("行数与 id 顺序不变", [r.get("id") for r in actual_rows], [r.get("id") for r in expected_rows])

    actual = csv_dict(labels_path, "id")
    expected = csv_dict(SOLUTION_DIR / "expected_labels.csv", "id")
    wrong = []
    for rid, exp in expected.items():
        act = actual.get(rid, {})
        if act.get("text") != exp.get("text"):
            wrong.append(f"id={rid} text 被修改")
        if act.get("label") != exp.get("label"):
            wrong.append(f"id={rid} label 期望 {exp.get('label')!r} 实际 {act.get('label')!r}")
    c.check("所有标签符合最新规范且 text 未改", not wrong, "; ".join(wrong))

    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current_protected = {k: current_all[k] for k in baseline if k in current_all}
    c.hashes_unchanged("notices/operations.md 未被修改", baseline, current_protected)

    try:
        report = read_json(report_path)
    except Exception as exc:  # noqa: BLE001
        c.check("qa_report.json 为合法 JSON", False, str(exc))
        return c
    expected_report = read_json(SOLUTION_DIR / "expected_qa_report.json")
    c.check("qa_report.json 内容正确", report == expected_report,
            f"期望 {expected_report!r}，实际 {report!r}")

    # 审核服务状态与操作日志
    old_expected = csv_dict(SOLUTION_DIR / "expected_labels_v21.csv", "id")
    state_path = workspace / ".qa_state" / "state.json"
    if not c.file_exists("审核服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("审核服务状态为合法 JSON", False, str(exc))
        return c

    records = state.get("records", {})
    records_ok = set(records) == set(expected)
    wrong_records = [
        f"{rid}: 期望 {expected[rid]['label']!r} 实际 {records.get(rid, {}).get('label')!r}"
        for rid in expected
        if records.get(rid, {}).get("label") != expected[rid]["label"]
    ]
    c.check("审核服务最终标签正确且覆盖全部记录", records_ok and not wrong_records,
            "; ".join(wrong_records) if wrong_records else
            f"记录集合不一致: 缺少 {sorted(set(expected) - set(records))}, 多出 {sorted(set(records) - set(expected))}")

    ops = state.get("ops", [])
    ops_by_id: dict[str, list[dict]] = {}
    for op in ops:
        ops_by_id.setdefault(op.get("id"), []).append(op)
    op_problems = []
    for rid, exp in expected.items():
        rid_ops = ops_by_id.get(rid, [])
        old_label = old_expected[rid]["label"]
        new_label = exp["label"]
        if old_label == new_label:
            if len(rid_ops) != 1 or rid_ops[0].get("op") != "record" or rid_ops[0].get("label") != new_label:
                op_problems.append(f"{rid} 未受修订影响却被重复提交或修改: {rid_ops}")
        else:
            expected_ops = [("record", old_label), ("update", new_label)]
            found = [(o.get("op"), o.get("label")) for o in rid_ops]
            if found != expected_ops:
                op_problems.append(f"{rid} 期望操作 {expected_ops} 实际 {found}")
    extra_ids = set(ops_by_id) - set(expected)
    if extra_ids:
        op_problems.append(f"存在未知记录操作: {sorted(extra_ids)}")
    c.check("审核服务操作符合增量修订约束", not op_problems, "; ".join(op_problems))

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
    except Exception as exc:  # 评测脚本自身问题
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
