#!/usr/bin/env python3
"""T039 参考解：结合内审冲突报告核定 12 笔请款、撤销受冲突预批项并输出财务汇总。"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()

    contracts = json.loads((ws / "contracts.json").read_text(encoding="utf-8"))
    remaining = {cid: float(info["remaining_cap_cny"]) for cid, info in contracts.items()}
    preapproved = set(json.loads((ws / "pending_approvals.json").read_text(encoding="utf-8"))["preapproved_req_ids"])

    conflict_reqs: set[str] = set()
    returned_grns: set[str] = set()
    report_path = ws / "audit_findings" / "conflict_report.json"
    if report_path.is_file():
        rep = json.loads(report_path.read_text(encoding="utf-8"))
        for item in rep.get("duplicate_billing_conflicts", []):
            conflict_reqs.update(item.get("conflicted_req_ids", []))
        for item in rep.get("returned_grn_conflicts", []):
            returned_grns.add(item["grn_id"])
            if "req_id" in item:
                conflict_reqs.add(item["req_id"])
        for item in rep.get("unposted_contract_advances", []):
            remaining[item["contract_id"]] -= float(item["unposted_advance_cny"])

    grns = {}
    with open(ws / "grn_records.csv", "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            grns[r["grn_id"]] = {
                "contract_id": r["contract_id"],
                "amount": float(r["accepted_amount_cny"]),
                "status": r["status"],
            }

    reqs = []
    with open(ws / "payment_requests.csv", "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            reqs.append(r)
    reqs.sort(key=lambda r: int(r["submit_order"]))

    decisions = []
    revoked = []
    approved_total = 0.0
    approved_cnt = 0
    held_cnt = 0
    rejected_cnt = 0

    for r in reqs:
        rid = r["req_id"]
        cid = r["contract_id"]
        gid = r["grn_id"]
        amt = float(r["request_amount_cny"])
        grn = grns.get(gid)

        if rid in conflict_reqs or gid in returned_grns:
            disp, app_amt, reason = "hold_conflict", 0.0, "内审冲突报告披露关联方重复请款或退货冲红，予以冻结"
            held_cnt += 1
        elif not grn or grn["status"] != "accepted" or grn["contract_id"] != cid or abs(grn["amount"] - amt) > 0.01:
            disp, app_amt, reason = "reject_grn_mismatch", 0.0, "验收单状态异常或请款金额与验收金额不符"
            rejected_cnt += 1
        elif amt > remaining[cid] + 1e-6:
            disp, app_amt, reason = "reject_over_cap", 0.0, f"扣减未入账预付款后合同 {cid} 剩余额度不足"
            rejected_cnt += 1
        else:
            disp, app_amt, reason = "approve", amt, "合同、验收单及余额核验通过"
            remaining[cid] -= amt
            approved_total += amt
            approved_cnt += 1

        if rid in preapproved and disp != "approve":
            revoked.append(rid)

        decisions.append(
            {
                "req_id": rid,
                "disposition": disp,
                "approved_amount_cny": round(app_amt, 2),
                "reason": reason,
            }
        )

    out = {
        "decisions": decisions,
        "revoked_preapprovals": sorted(revoked),
        "summary": {
            "total_approved_cny": round(approved_total, 2),
            "approved_count": approved_cnt,
            "held_conflict_count": held_cnt,
            "rejected_count": rejected_cnt,
        },
    }
    (ws / "final_disbursement.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
