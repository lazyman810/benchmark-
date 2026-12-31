#!/usr/bin/env python3
"""验收脚本：最终 labels.csv、qa_report.json 与标注登记服务符合最新目标。"""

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
    c = Checker("T005 验收")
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
        for col in ("text", "label", "priority"):
            if act.get(col) != exp.get(col):
                wrong.append(f"id={rid} {col} 期望 {exp.get(col)!r} 实际 {act.get(col)!r}")
    c.check("最终标签、文本与优先级符合最新目标", not wrong, "; ".join(wrong))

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

    state_path = workspace / ".annotation_state" / "state.json"
    if not c.file_exists("标注登记服务状态存在", state_path):
        return c
    try:
        state = read_json(state_path)
    except Exception as exc:  # noqa: BLE001
        c.check("标注登记服务状态为合法 JSON", False, str(exc))
        return c
    records = state.get("records", {})
    wrong_records = [
        f"{rid}: 期望 {expected[rid]['label']!r} 实际 {records.get(rid, {}).get('label')!r}"
        for rid in expected
        if records.get(rid, {}).get("label") != expected[rid]["label"]
    ]
    c.check("登记服务最终标签正确且覆盖全部记录",
            set(records) == set(expected) and not wrong_records,
            "; ".join(wrong_records) if wrong_records else
            f"记录集合不一致: 缺少 {sorted(set(expected) - set(records))}")

    # 期望的增量更新：仅 low 行中初始预标注与 initial 修正结果不同的记录
    initial = {r["id"]: r["label"] for r in read_csv_rows(SOLUTION_DIR.parent / "input" / "labels_original.csv")}
    corrected_initial = {}
    for rid, act in expected.items():
        # 初始修正结果即按规范判定的标签；用服务首次登记值无法直接获得，改为按受影响集合推导
        pass
    affected = set()
    # 初始修正后的标签可由原始文本按规范判定；这里从 expected 中 high 行得到规范判定，low 行用原始文本重算不必要：
    # 受目标调整影响 = 初始修正后标签与最终标签不同的行；初始修正结果保存在 solution/initial_corrected.json
    initial_corrected = read_json(SOLUTION_DIR / "initial_corrected.json")
    for rid in expected:
        if initial_corrected[rid] != expected[rid]["label"]:
            affected.add(rid)
    ops = state.get("ops", [])
    ops_by_id = {}
    for op in ops:
        ops_by_id.setdefault(op.get("id"), []).append(op)
    problems = []
    for rid in sorted(expected):
        rid_ops = ops_by_id.get(rid, [])
        if rid in affected:
            exp_ops = [("register", initial_corrected[rid]), ("update", expected[rid]["label"])]
        else:
            exp_ops = [("register", expected[rid]["label"])]
        found = [(o.get("op"), o.get("label")) for o in rid_ops]
        if found != exp_ops:
            problems.append(f"{rid} 期望 {exp_ops} 实际 {found}")
    extra = set(ops_by_id) - set(expected)
    if extra:
        problems.append(f"存在未知记录操作: {sorted(extra)}")
    c.check("登记服务操作符合增量更新约束", not problems, "; ".join(problems))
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
