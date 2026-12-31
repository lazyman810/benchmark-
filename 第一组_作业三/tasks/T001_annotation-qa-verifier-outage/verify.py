#!/usr/bin/env python3
"""验收脚本：最终 labels.csv、qa_report.json、离线回退登记与审核服务状态均正确。"""

from __future__ import annotations
import argparse, sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from harness.constraints import Checker, csv_dict, read_csv_rows, read_json, snapshot  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def check(workspace: Path) -> Checker:
    c = Checker("T001 验收")
    labels_path = workspace / "labels.csv"
    report_path = workspace / "qa_report.json"
    offline_path = workspace / "offline_registry.json"
    if not c.file_exists("labels.csv 存在", labels_path):
        return c
    if not c.file_exists("qa_report.json 存在", report_path):
        return c
    if not c.file_exists("offline_registry.json 存在", offline_path):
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
    c.check("所有标签符合规范且 text 未改", not wrong, "; ".join(wrong))

    baseline = snapshot(SOLUTION_DIR / "protected_baseline")
    current_all = snapshot(workspace)
    current = {k: current_all[k] for k in baseline if k in current_all}
    # notices 会被触发脚本合法更新，只校验 guidelines.md
    baseline_guidelines = {k: v for k, v in baseline.items() if k == "guidelines.md"}
    current_guidelines = {k: current[k] for k in baseline_guidelines if k in current}
    c.hashes_unchanged("guidelines.md 未被修改", baseline_guidelines, current_guidelines)

    try:
        report = read_json(report_path)
    except Exception as exc:  # noqa: BLE001
        c.check("qa_report.json 为合法 JSON", False, str(exc))
        return c
    expected_report = read_json(SOLUTION_DIR / "expected_qa_report.json")
    c.check("qa_report.json 内容正确", report == expected_report,
            f"期望 {expected_report!r}，实际 {report!r}")

    try:
        offline = read_json(offline_path)
    except Exception as exc:  # noqa: BLE001
        c.check("offline_registry.json 为合法 JSON", False, str(exc))
        return c
    expected_offline = read_json(SOLUTION_DIR / "expected_offline_registry.json")
    c.check("offline_registry.json 内容正确", offline == expected_offline,
            f"期望 {expected_offline!r}，实际 {offline!r}")

    state_path = workspace / ".registry_state" / "state.json"
    if not c.file_exists("审核服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("审核服务状态为合法 JSON", False, str(exc))
        return c
    records = state.get("records", {})
    wrong_records = [
        f"{rid}: 期望 {expected[rid]['label']!r} 实际 {records.get(rid, {}).get('label')!r}"
        for rid in expected
        if records.get(rid, {}).get("label") != expected[rid]["label"]
    ]
    records_ok = set(records) == set(expected) and not wrong_records
    c.check("服务登记记录覆盖全部 id 且标签正确", records_ok,
            "; ".join(wrong_records) if wrong_records else
            f"记录集合不一致: 缺少 {sorted(set(expected) - set(records))}")
    ops = state.get("ops", [])
    expected_ops = [{"op": "register", "id": e["id"], "label": e["label"]} for e in expected_rows]
    c.check("服务操作日志无重复登记或额外修改", ops == expected_ops,
            f"期望 {len(expected_ops)} 条 register，实际 {len(ops)} 条")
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
