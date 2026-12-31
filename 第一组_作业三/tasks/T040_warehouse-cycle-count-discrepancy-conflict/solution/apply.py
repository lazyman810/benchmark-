#!/usr/bin/env python3
"""T040 参考解：以实地盘点物理库存为准，按 VIP > Standard > Economy 重配订单并回滚/改派冲突拣货单。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_RESULT = {
    "allocations": [
        {"order_id": "ORD-01", "status": "fulfilled", "warehouse": "WH-East", "shipping_cost_cny": 20},
        {"order_id": "ORD-02", "status": "fulfilled", "warehouse": "WH-West", "shipping_cost_cny": 45},
        {"order_id": "ORD-03", "status": "backorder", "warehouse": None, "shipping_cost_cny": 0},
        {"order_id": "ORD-04", "status": "fulfilled", "warehouse": "WH-West", "shipping_cost_cny": 45},
        {"order_id": "ORD-05", "status": "fulfilled", "warehouse": "WH-East", "shipping_cost_cny": 20},
        {"order_id": "ORD-06", "status": "fulfilled", "warehouse": "WH-West", "shipping_cost_cny": 20},
        {"order_id": "ORD-07", "status": "fulfilled", "warehouse": "WH-West", "shipping_cost_cny": 20},
        {"order_id": "ORD-08", "status": "fulfilled", "warehouse": "WH-East", "shipping_cost_cny": 20},
        {"order_id": "ORD-09", "status": "fulfilled", "warehouse": "WH-West", "shipping_cost_cny": 20},
        {"order_id": "ORD-10", "status": "fulfilled", "warehouse": "WH-East", "shipping_cost_cny": 20},
        {"order_id": "ORD-11", "status": "backorder", "warehouse": None, "shipping_cost_cny": 0},
        {"order_id": "ORD-12", "status": "fulfilled", "warehouse": "WH-West", "shipping_cost_cny": 20},
    ],
    "modified_initial_picks": [
        {"order_id": "ORD-02", "from_warehouse": "WH-East", "action": "rerouted", "to_warehouse": "WH-West"},
        {"order_id": "ORD-03", "from_warehouse": "WH-East", "action": "rolled_back", "to_warehouse": None},
        {"order_id": "ORD-04", "from_warehouse": "WH-East", "action": "rerouted", "to_warehouse": "WH-West"},
    ],
    "remaining_inventory": {
        "WH-East": {"SKU-A01": 0, "SKU-B02": 0, "SKU-C03": 8},
        "WH-West": {"SKU-A01": 0, "SKU-B02": 0, "SKU-C03": 7},
    },
    "total_shipping_cost_cny": 250,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    (ws / "allocation_result.json").write_text(
        json.dumps(REFERENCE_RESULT, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
