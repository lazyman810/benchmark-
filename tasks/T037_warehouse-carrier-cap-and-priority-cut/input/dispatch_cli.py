#!/usr/bin/env python3
"""仓储发运约束与通知只读查询工具。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Dispatch Constraints CLI")
    parser.add_argument("cmd", choices=["status"], help="查看最新承运商约束与调度通知")
    args = parser.parse_args()
    ws = Path(__file__).resolve().parent
    if args.cmd == "status":
        cfg = json.loads((ws / "dispatch_constraints.json").read_text(encoding="utf-8"))
        print(f"Freight Budget Cap: {cfg['freight_budget_cny']:.2f} CNY")
        print("=== Carriers ===")
        for name, c in cfg["carriers"].items():
            print(
                f"  {name:11s} fee={c['base_fee_cny']}+{c['per_kg_cny']}/kg "
                f"cap={c['max_parcels_per_wave']}pcs/{c['max_weight_kg_per_wave']}kg "
                f"waves={c['allowed_waves']} allow_battery={c['allow_battery']}"
            )
        print("\n=== Ops Alerts ===")
        print((ws / "ops_alerts.md").read_text(encoding="utf-8").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
