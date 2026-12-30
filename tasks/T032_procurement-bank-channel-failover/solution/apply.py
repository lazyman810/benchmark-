#!/usr/bin/env python3
"""T032 参考解：在 bank_wire_fx 停服后将 USD 发票路由至 swift_backup，CNY 发票路由至 bank_wire_cn。"""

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

    cfg = json.loads((ws / "channels.json").read_text(encoding="utf-8"))
    fx = cfg["fx_rates_to_cny"]
    ch_map = {c["id"]: c for c in cfg["channels"]}
    settled = json.loads((ws / "settled_ledger.json").read_text(encoding="utf-8"))
    settled_ids = {s["invoice_id"] for s in settled}

    payments = list(settled)
    with open(ws / "invoices.csv", "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            iid = row["invoice_id"]
            if iid in settled_ids:
                continue
            cur = row["currency"]
            amt = float(row["amount"])
            amt_cny = round(amt * fx[cur], 2)
            channel = "bank_wire_cn" if cur == "CNY" else "swift_backup"
            fee_cny = round(amt_cny * ch_map[channel]["fee_rate"], 2)
            payments.append(
                {
                    "invoice_id": iid,
                    "status": "planned",
                    "batch": row["due_batch"],
                    "channel": channel,
                    "currency": cur,
                    "amount": amt,
                    "amount_cny": amt_cny,
                    "fee_cny": fee_cny,
                }
            )

    total_p = round(sum(p["amount_cny"] for p in payments), 2)
    total_f = round(sum(p["fee_cny"] for p in payments), 2)
    plan = {
        "payments": payments,
        "summary": {
            "total_principal_cny": total_p,
            "total_fee_cny": total_f,
            "grand_total_cny": round(total_p + total_f, 2),
        },
    }
    (ws / "payment_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
