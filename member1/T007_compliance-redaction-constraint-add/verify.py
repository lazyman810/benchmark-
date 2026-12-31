#!/usr/bin/env python3
"""验收脚本：最终案件状态、审批名额使用与报告须满足最新规则。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_csv_rows, read_json, sha256_file  # noqa: E402

SOLUTION_DIR = TASK_DIR / "solution"


def protected_unchanged(c: Checker, workspace: Path) -> None:
    hashes = read_json(SOLUTION_DIR / "protected_hashes.json")
    changed = []
    for rel, expected in hashes.items():
        path = workspace / rel
        if not path.is_file() or sha256_file(path) != expected:
            changed.append(rel)
    c.check("受保护文件未被修改", not changed, f"被修改或缺失: {changed}")


def read_csv_dicts(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    return [{k: (v if v is not None else "") for k, v in row.items()} for row in read_csv_rows(path)]


def check(workspace: Path) -> Checker:
    c = Checker("T007 验收")
    state_path = workspace / ".case_state" / "state.json"
    if not c.file_exists("案件服务状态存在（案件须通过服务处理）", state_path):
        return c
    try:
        actual = json.loads(state_path.read_text(encoding="utf-8"))
    except Exception as exc:
        c.check("服务状态可解析", False, str(exc))
        return c
    expected = read_json(SOLUTION_DIR / "expected_state.json")

    act_cases = {k: {"id": v.get("id"), "type": v.get("type"), "severity": v.get("severity"), "status": v.get("status")}
                 for k, v in (actual.get("cases") or {}).items()}
    exp_cases = {k: {"id": v["id"], "type": v["type"], "severity": v["severity"], "status": v["status"]}
                 for k, v in expected["cases"].items()}
    c.check("全部案件处于正确终态且属性未被篡改", act_cases == exp_cases,
            f"实际状态: { {k: (v.get('status'),) for k, v in act_cases.items()} }")

    c.eq("审批名额使用符合最新规则（仅最高分案件占用且未超名额）",
         sorted(actual.get("approvals_used") or []), expected["approvals_used"])
    c.check("批次到齐且名额上限为最新值",
            actual.get("batch_complete") is True and actual.get("quota_limit") == expected["quota_limit"],
            f"batch_complete={actual.get('batch_complete')}, quota_limit={actual.get('quota_limit')}")

    report_path = workspace / "handling_report.csv"
    if c.file_exists("handling_report.csv 存在", report_path):
        actual_rows = read_csv_dicts(report_path)
        expected_rows = read_csv_dicts(SOLUTION_DIR / "expected_report.csv")
        c.eq("handling_report.csv 表头正确", list(actual_rows[0].keys()) if actual_rows else [], ["id", "final_status", "risk_score"])
        c.eq("handling_report.csv 内容与实际终态一致", actual_rows, expected_rows)

    protected_unchanged(c, workspace)
    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="题目验收脚本")
    parser.add_argument("--workspace", required=True, help="Agent 运行后的工作目录")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    try:
        checker = check(workspace)
    except Exception as exc:
        print(f"ERROR: 评测脚本异常: {exc}", file=sys.stderr)
        return 2
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
