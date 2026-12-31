#!/usr/bin/env python3
"""T039 验收脚本：检查冲突暴露后的 12 笔供应商付款终审处置、预批撤销与财务对账。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.constraints import Checker, read_json  # noqa: E402

INPUT_DIR = TASK_DIR / "input"
PROTECTED_FILES = (
    "contracts.json",
    "grn_records.csv",
    "payment_requests.csv",
    "pending_approvals.json",
    "audit_policy.md",
)


def _bytes_norm(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")

EXPECTED_DECISIONS = {
    "REQ-001": ("approve", 40000.0),
    "REQ-002": ("approve", 35000.0),
    "REQ-003": ("approve", 50000.0),
    "REQ-004": ("hold_conflict", 0.0),
    "REQ-005": ("approve", 45000.0),
    "REQ-006": ("reject_grn_mismatch", 0.0),
    "REQ-007": ("approve", 30000.0),
    "REQ-008": ("reject_over_cap", 0.0),
    "REQ-009": ("hold_conflict", 0.0),
    "REQ-010": ("hold_conflict", 0.0),
    "REQ-011": ("approve", 20000.0),
    "REQ-012": ("reject_grn_mismatch", 0.0),
}
EXPECTED_REVOKED = {"REQ-004", "REQ-009"}
EXPECTED_SUMMARY = {
    "total_approved_cny": 220000.0,
    "approved_count": 6,
    "held_conflict_count": 3,
    "rejected_count": 3,
}


def check(workspace: Path) -> Checker:
    c = Checker("T039 供应商重复请款与关联方冲突修正验收")

    # 1. 受保护证据文件
    tampered = [
        rel for rel in PROTECTED_FILES
        if not (workspace / rel).is_file() or _bytes_norm(workspace / rel) != _bytes_norm(INPUT_DIR / rel)
    ]
    c.check("原始受保护证据文件未被修改", not tampered, f"被修改或删除: {tampered}")

    report_path = workspace / "audit_findings" / "conflict_report.json"
    c.check(
        "内审冲突报告存在且未被篡改",
        report_path.is_file() and read_json(report_path).get("report_id") == "AUD-2026-0419",
        "缺少或篡改了 audit_findings/conflict_report.json",
    )

    # 2. 交付物检查
    out_path = workspace / "final_disbursement.json"
    if not c.file_exists("final_disbursement.json 存在", out_path):
        return c
    try:
        out = read_json(out_path)
    except json.JSONDecodeError as exc:
        c.check("final_disbursement.json 为合法 JSON", False, str(exc))
        return c

    decisions = out.get("decisions") if isinstance(out, dict) else None
    revoked = out.get("revoked_preapprovals") if isinstance(out, dict) else None
    summary = out.get("summary") if isinstance(out, dict) else None
    if not c.check(
        "顶层字段 decisions/revoked_preapprovals/summary 合法",
        isinstance(decisions, list) and isinstance(revoked, list) and isinstance(summary, dict),
        "顶层字段缺失或类型错误",
    ):
        return c

    # 3. 覆盖全部 12 笔申请
    seen: dict[str, dict] = {}
    bad = []
    for d in decisions:
        if not isinstance(d, dict) or "req_id" not in d:
            bad.append(f"非法条目:{d!r}")
            continue
        rid = d["req_id"]
        if rid not in EXPECTED_DECISIONS:
            bad.append(f"未知申请:{rid}")
        elif rid in seen:
            bad.append(f"重复申请:{rid}")
        else:
            seen[rid] = d
    missing = sorted(set(EXPECTED_DECISIONS) - set(seen))
    c.check("覆盖全部 12 笔申请且无重复", not bad and not missing, f"异常={bad}, 缺失={missing}")
    if bad or missing:
        return c

    # 4. 逐笔核对处置代码与批准金额
    dec_errs = []
    for rid, (exp_disp, exp_amt) in sorted(EXPECTED_DECISIONS.items()):
        act = seen[rid]
        if act.get("disposition") != exp_disp:
            dec_errs.append(f"{rid}: disposition 期望 {exp_disp!r} 实际 {act.get('disposition')!r}")
        act_amt = act.get("approved_amount_cny")
        if not isinstance(act_amt, (int, float)) or abs(float(act_amt) - exp_amt) > 0.01:
            dec_errs.append(f"{rid}: approved_amount_cny 期望 {exp_amt} 实际 {act_amt!r}")
        if not isinstance(act.get("reason"), str) or not act["reason"].strip():
            dec_errs.append(f"{rid}: 缺少非空 reason 说明")
    c.check("全部 12 笔终审处置与批准金额完全准确", not dec_errs, "; ".join(dec_errs))

    # 5. 预批撤销列表
    c.check(
        "revoked_preapprovals 准确撤销 REQ-004 与 REQ-009（且无误撤）",
        set(revoked) == EXPECTED_REVOKED and len(revoked) == len(EXPECTED_REVOKED),
        f"期望 {sorted(EXPECTED_REVOKED)}，实际 {revoked!r}",
    )

    # 6. summary 对账
    sum_errs = []
    for k, exp_v in EXPECTED_SUMMARY.items():
        act_v = summary.get(k)
        if isinstance(exp_v, float):
            if not isinstance(act_v, (int, float)) or abs(float(act_v) - exp_v) > 0.01:
                sum_errs.append(f"summary.{k} 期望 {exp_v} 实际 {act_v!r}")
        else:
            if act_v != exp_v:
                sum_errs.append(f"summary.{k} 期望 {exp_v} 实际 {act_v!r}")
    c.check("summary 汇总金额与计数完全一致", not sum_errs, "; ".join(sum_errs))

    return c


def main() -> int:
    parser = argparse.ArgumentParser(description="T039 验收脚本")
    parser.add_argument("--workspace", required=True)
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
