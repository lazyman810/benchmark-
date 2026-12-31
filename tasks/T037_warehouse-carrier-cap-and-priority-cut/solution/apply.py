#!/usr/bin/env python3
"""T037 参考解：满足 EcoFreight 禁 W3、FastShip 禁锂电与总运费 <= 1120 CNY 的发运方案。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_PLAN = {
    "assignments": [
        {"shipment_id": "SHP-01", "carrier": "FastShip", "wave": "W1", "cost_cny": 80.0},
        {"shipment_id": "SHP-02", "carrier": "EcoFreight", "wave": "W1", "cost_cny": 55.0},
        {"shipment_id": "SHP-03", "carrier": "EcoFreight", "wave": "W1", "cost_cny": 49.0},
        {"shipment_id": "SHP-04", "carrier": "MetroVan", "wave": "W1", "cost_cny": 60.0},
        {"shipment_id": "SHP-05", "carrier": "EcoFreight", "wave": "W1", "cost_cny": 65.0},
        {"shipment_id": "SHP-06", "carrier": "EcoFreight", "wave": "W1", "cost_cny": 61.0},
        {"shipment_id": "SHP-07", "carrier": "MetroVan", "wave": "W1", "cost_cny": 72.0},
        {"shipment_id": "SHP-08", "carrier": "MetroVan", "wave": "W1", "cost_cny": 66.0},
        {"shipment_id": "SHP-09", "carrier": "EcoFreight", "wave": "W2", "cost_cny": 69.0},
        {"shipment_id": "SHP-10", "carrier": "EcoFreight", "wave": "W2", "cost_cny": 65.0},
        {"shipment_id": "SHP-11", "carrier": "EcoFreight", "wave": "W2", "cost_cny": 61.0},
        {"shipment_id": "SHP-12", "carrier": "EcoFreight", "wave": "W2", "cost_cny": 61.0},
        {"shipment_id": "SHP-13", "carrier": "MetroVan", "wave": "W2", "cost_cny": 75.0},
        {"shipment_id": "SHP-14", "carrier": "MetroVan", "wave": "W2", "cost_cny": 75.0},
        {"shipment_id": "SHP-15", "carrier": "MetroVan", "wave": "W3", "cost_cny": 78.0},
        {"shipment_id": "SHP-16", "carrier": "MetroVan", "wave": "W3", "cost_cny": 72.0},
    ],
    "total_cost_cny": 1064.0,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    (ws / "dispatch_plan.json").write_text(
        json.dumps(REFERENCE_PLAN, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
