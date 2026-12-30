#!/usr/bin/env python3
"""T038 参考解：满足 Hall-A B2 禁排、S09 VIP 隔离与 22000 CNY 预算红线的会场排程。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_SCHEDULE = {
    "assignments": [
        {"session_id": "S01", "hall": "Hall-A", "block": "B1", "cost_cny": 3000},
        {"session_id": "S02", "hall": "Hall-B", "block": "B1", "cost_cny": 2200},
        {"session_id": "S03", "hall": "Hall-C", "block": "B1", "cost_cny": 1500},
        {"session_id": "S04", "hall": "Hall-D", "block": "B1", "cost_cny": 1000},
        {"session_id": "S05", "hall": "Hall-B", "block": "B2", "cost_cny": 2200},
        {"session_id": "S06", "hall": "Hall-C", "block": "B2", "cost_cny": 1500},
        {"session_id": "S07", "hall": "Hall-D", "block": "B2", "cost_cny": 1000},
        {"session_id": "S08", "hall": "Hall-C", "block": "B3", "cost_cny": 1500},
        {"session_id": "S09", "hall": "Hall-A", "block": "B3", "cost_cny": 3000},
        {"session_id": "S10", "hall": "Hall-D", "block": "B3", "cost_cny": 1000},
        {"session_id": "S11", "hall": "Hall-B", "block": "B4", "cost_cny": 2200},
        {"session_id": "S12", "hall": "Hall-D", "block": "B4", "cost_cny": 1000},
    ],
    "total_cost_cny": 21100,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    (ws / "summit_schedule.json").write_text(
        json.dumps(REFERENCE_SCHEDULE, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
