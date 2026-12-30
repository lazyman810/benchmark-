#!/usr/bin/env python3
"""本地资金通道状态只读查询工具。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Treasury CLI")
    parser.add_argument("cmd", choices=["channels"], help="查看当前结算通道与公告")
    args = parser.parse_args()
    ws = Path(__file__).resolve().parent
    if args.cmd == "channels":
        cfg = json.loads((ws / "channels.json").read_text(encoding="utf-8"))
        print(f"Budget Cap: {cfg['budget_cap_cny']:.2f} CNY | FX: {cfg['fx_rates_to_cny']}")
        print("=== Channels ===")
        for ch in cfg["channels"]:
            print(
                f"  {ch['id']:16s} status={ch['status']:11s} "
                f"currencies={ch['currencies']} fee={ch['fee_rate']*100:.2f}% "
                f"limit/batch={ch['per_batch_limit_cny']:.0f} CNY"
            )
        print("\n=== Notices ===")
        print((ws / "treasury_notices.md").read_text(encoding="utf-8").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
