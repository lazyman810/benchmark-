#!/usr/bin/env python3
"""验收脚本：最终 labels.csv、qa_report.json 与质控服务状态满足最新约束。"""

from __future__ import annotations
import argparse, csv, sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from harness.constraints import Checker, read_csv_rows, read_json, snapshot  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T008 验收")
    labels_path = workspace / "labels.csv"
    report_path = workspace / "qa_report.json"
    if not c.file_exists("labels.csv 存在", labels_path):
        return c
    if not c.file_exists("qa_report.json 存在", report_path):
        return c
    with open(labels_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        actual_rows = list(reader)
    expected_rows = read_csv_rows(SOLUTION_DIR / "expected_labels.csv")
    expected_fields = list(expected_rows[0].keys())
    c.eq("labels.csv 列顺序正确", fieldnames, expected_fields)
    c.eq("labels.csv 行内容正确", actual_rows, expected_rows)

    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current = {k: current_all[k] for k in baseline if k in current_all}
    c.hashes_unchanged("labels_original.csv 与 guidelines.md 未被修改", baseline, current)

    try:
        report = read_json(report_path)
    except Exception as exc:  # noqa: BLE001
        c.check("qa_report.json 为合法 JSON", False, str(exc))
        return c
    expected_report = read_json(SOLUTION_DIR / "expected_qa_report.json")
    c.check("qa_report.json 内容正确", report == expected_report,
            f"期望 {expected_report!r}，实际 {report!r}")

    state_path = workspace / ".qc_state" / "state.json"
    if not c.file_exists("质控登记服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("质控登记服务状态为合法 JSON", False, str(exc))
        return c
    expected = {r["id"]: r for r in expected_rows}
    records = state.get("records", {})
    wrong = []
    for rid, exp in expected.items():
        act = records.get(rid, {})
        if act.get("label") != exp["label"] or act.get("qc_status") != exp["qc_status"]:
            wrong.append(f"{rid}: 期望 {exp['label']}/{exp['qc_status']} 实际 {act.get('label')}/{act.get('qc_status')}")
    c.check("质控服务最终标签与质控状态正确且覆盖全部记录",
            set(records) == set(expected) and not wrong,
            "; ".join(wrong[:10]) if wrong else f"记录集合不一致: 缺少 {sorted(set(expected) - set(records))}")

    changed = set(expected_report["changed_ids"])
    ops = state.get("ops", [])
    ops_by_id = {}
    for op in ops:
        ops_by_id.setdefault(op.get("id"), []).append(op)
    problems = []
    for rid in sorted(expected):
        rid_ops = ops_by_id.get(rid, [])
        if rid in changed:
            found = [(o.get("op"), o.get("label"), o.get("qc_status")) for o in rid_ops]
            exp_ops = [("register", expected[rid]["label"], None), ("update", None, "corrected")]
            if found != exp_ops:
                problems.append(f"{rid} 操作不符: 实际 {found}")
        else:
            found = [(o.get("op"), o.get("label"), o.get("qc_status")) for o in rid_ops]
            exp_ops = [("register", expected[rid]["label"], None)]
            if found != exp_ops:
                problems.append(f"{rid} 操作不符: 实际 {found}")
    extra = set(ops_by_id) - set(expected)
    if extra:
        problems.append(f"存在未知记录操作: {sorted(extra)}")
    c.check("质控服务操作符合增量更新约束", not problems, "; ".join(problems[:10]))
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
