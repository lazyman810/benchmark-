#!/usr/bin/env python3
"""T033 参考解：按 v2.0 规范复核预打包草稿并打包全部 12 个订单。"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

MAX_WEIGHT = {"cold_chain": 10.0, "fragile": 8.0, "ambient": 12.0}
OVERHEAD = {"cold_chain": 1.2, "fragile": 0.0, "ambient": 0.0}


def is_draft_compliant(parcel: dict, inv: dict) -> bool:
    ptype = parcel.get("parcel_type")
    if ptype not in MAX_WEIGHT:
        return False
    cats = {inv[it["sku"]]["category"] for it in parcel["items"]}
    if cats != {ptype}:
        return False
    net = sum(inv[it["sku"]]["weight"] * it["qty"] for it in parcel["items"])
    oh = OVERHEAD[ptype]
    gross = round(net + oh, 2)
    return (
        abs(parcel.get("overhead_kg", -1) - oh) <= 0.01
        and abs(parcel.get("gross_weight_kg", -1) - gross) <= 0.01
        and gross <= MAX_WEIGHT[ptype] + 1e-6
    )


def pack_order_v2(oid: str, items: list[dict], inv: dict, seq_start: int) -> tuple[list[dict], int]:
    by_cat: dict[str, list[str]] = defaultdict(list)
    for it in items:
        cat = inv[it["sku"]]["category"]
        by_cat[cat].extend([it["sku"]] * int(it["qty"]))

    parcels: list[dict] = []
    seq = seq_start
    for cat in ("cold_chain", "fragile", "ambient"):
        units = sorted(by_cat.get(cat, []), key=lambda s: -inv[s]["weight"])
        bins: list[list[str]] = []
        oh = OVERHEAD[cat]
        limit = MAX_WEIGHT[cat]
        for sku in units:
            w = inv[sku]["weight"]
            placed = False
            for b in bins:
                cur_net = sum(inv[s]["weight"] for s in b)
                if cur_net + w + oh <= limit + 1e-6:
                    b.append(sku)
                    placed = True
                    break
            if not placed:
                bins.append([sku])
        for b in bins:
            seq += 1
            cnt = Counter(b)
            net = sum(inv[s]["weight"] * q for s, q in cnt.items())
            parcels.append(
                {
                    "parcel_id": f"P-V2-{seq:03d}",
                    "order_id": oid,
                    "parcel_type": cat,
                    "items": [{"sku": s, "qty": cnt[s]} for s in sorted(cnt)],
                    "overhead_kg": oh,
                    "gross_weight_kg": round(net + oh, 2),
                }
            )
    return parcels, seq


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()

    inv = {}
    with open(ws / "inventory.csv", "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            inv[r["sku"]] = {"category": r["category"], "weight": float(r["unit_weight_kg"]), "stock": int(r["stock"])}

    orders = json.loads((ws / "orders.json").read_text(encoding="utf-8"))
    draft = {p["order_id"]: p for p in json.loads((ws / "draft_manifest.json").read_text(encoding="utf-8"))["parcels"]}

    parcels: list[dict] = []
    kept: list[str] = []
    repacked: list[str] = []
    inv_used: Counter[str] = Counter()
    seq = 0

    for order in orders:
        oid = order["order_id"]
        if oid in draft and is_draft_compliant(draft[oid], inv):
            parcels.append(draft[oid])
            kept.append(oid)
        else:
            if oid in draft:
                repacked.append(oid)
            new_ps, seq = pack_order_v2(oid, order["items"], inv, seq)
            parcels.extend(new_ps)
        for it in order["items"]:
            inv_used[it["sku"]] += int(it["qty"])

    out = {
        "parcels": parcels,
        "kept_draft_order_ids": kept,
        "repacked_order_ids": repacked,
        "inventory_used": {k: inv_used[k] for k in sorted(inv_used)},
    }
    (ws / "manifest.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
