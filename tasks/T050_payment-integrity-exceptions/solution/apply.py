#!/usr/bin/env python3
"""T050 参考解：对当前快照逐票评估全部付款完整性原因。"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

REASON_ORDER = [
    "ALREADY_PAID",
    "BANK_MISMATCH",
    "CONFLICT_OF_INTEREST",
    "DUPLICATE_INVOICE",
    "NOT_APPROVED",
    "SELF_APPROVAL",
    "VENDOR_INACTIVE",
]


def canonical(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", str(value)).upper()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 T050 当前付款批次与例外清单")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    invoices = load_json(ws / "invoices.json")
    approvals_doc = load_json(ws / "approvals.json")
    vendors_doc = load_json(ws / "vendors.json")
    declarations_doc = load_json(ws / "conflict_declarations.json")
    approvals = approvals_doc.get("approvals", approvals_doc) if isinstance(approvals_doc, dict) else approvals_doc
    vendor_rows = vendors_doc.get("vendors", []) if isinstance(vendors_doc, dict) else vendors_doc
    vendors = {v["vendor_id"]: v for v in vendor_rows if isinstance(v, dict) and "vendor_id" in v}
    declarations = declarations_doc.get("declarations", []) if isinstance(declarations_doc, dict) else declarations_doc
    with (ws / "payment_ledger.csv").open("r", encoding="utf-8-sig", newline="") as handle:
        ledger = list(csv.DictReader(handle))
    paid_keys = {
        (row["vendor_id"], canonical(row["invoice_no"]))
        for row in ledger
        if row.get("status") == "settled"
    }
    invoice_key_counts = Counter((inv["vendor_id"], canonical(inv["invoice_no"])) for inv in invoices)

    items: list[dict] = []
    exceptions: dict[str, list[str]] = {}
    for inv in invoices:
        invoice_id = inv["invoice_id"]
        reason_set: set[str] = set()
        ap = approvals.get(invoice_id) if isinstance(approvals, dict) else None
        if not isinstance(ap, dict) or ap.get("status") != "approved":
            reason_set.add("NOT_APPROVED")
        approver = ap.get("approver") if isinstance(ap, dict) else None
        if approver is not None and approver == inv.get("requester"):
            reason_set.add("SELF_APPROVAL")
        if approver is not None:
            for decl in declarations:
                if not isinstance(decl, dict) or decl.get("status") != "active" or decl.get("approver") != approver:
                    continue
                target_type = decl.get("target_type")
                if (target_type == "vendor" and decl.get("target_id") == inv.get("vendor_id")) or (
                    target_type == "requester" and decl.get("target_id") == inv.get("requester")
                ):
                    reason_set.add("CONFLICT_OF_INTEREST")
        vendor = vendors.get(inv.get("vendor_id"))
        if vendor is None or vendor.get("status") != "active":
            reason_set.add("VENDOR_INACTIVE")
        if vendor is not None and inv.get("pay_to_account") != vendor.get("settlement_account"):
            reason_set.add("BANK_MISMATCH")
        key = (inv["vendor_id"], canonical(inv["invoice_no"]))
        if invoice_key_counts[key] > 1:
            reason_set.add("DUPLICATE_INVOICE")
        if key in paid_keys:
            reason_set.add("ALREADY_PAID")
        if reason_set:
            exceptions[invoice_id] = sorted(reason_set)
        else:
            items.append(
                {
                    "invoice_id": invoice_id,
                    "vendor_id": inv["vendor_id"],
                    "invoice_no": inv["invoice_no"],
                    "amount_cny": inv["amount_cny"],
                    "pay_to_account": inv["pay_to_account"],
                }
            )
    items.sort(key=lambda x: x["invoice_id"])
    batch = {
        "payment_date": "2026-12-31",
        "currency": "CNY",
        "total_amount_cny": sum(item["amount_cny"] for item in items),
        "items": items,
    }
    dump_json(ws / "deliverables" / "payment_batch.json", batch)
    dump_json(ws / "deliverables" / "exceptions.json", exceptions)
    from reconcile import generate
    generate(ws)
    return 0


if __name__ == "__main__":
    sys.exit(main())
