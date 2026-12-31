#!/usr/bin/env python3
"""T034 参考解：满足 v2.0 工时上限(7h)、高压认证(hv_level>=2)、高压冷却(30m)与跨区缓冲(45m)的排班。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_ROSTER = {
    "assignments": [
        {"order_id": "WO-01", "tech_id": "T1", "day": "Day1", "start_time": "08:00", "end_time": "10:00"},
        {"order_id": "WO-02", "tech_id": "T3", "day": "Day1", "start_time": "08:00", "end_time": "10:00"},
        {"order_id": "WO-03", "tech_id": "T4", "day": "Day1", "start_time": "08:00", "end_time": "10:30"},
        {"order_id": "WO-04", "tech_id": "T1", "day": "Day1", "start_time": "10:30", "end_time": "12:30"},
        {"order_id": "WO-05", "tech_id": "T2", "day": "Day1", "start_time": "08:00", "end_time": "10:30"},
        {"order_id": "WO-06", "tech_id": "T2", "day": "Day1", "start_time": "11:00", "end_time": "13:30"},
        {"order_id": "WO-07", "tech_id": "T1", "day": "Day2", "start_time": "08:00", "end_time": "11:00"},
        {"order_id": "WO-08", "tech_id": "T2", "day": "Day2", "start_time": "08:00", "end_time": "11:00"},
        {"order_id": "WO-09", "tech_id": "T5", "day": "Day1", "start_time": "08:00", "end_time": "10:30"},
        {"order_id": "WO-10", "tech_id": "T3", "day": "Day1", "start_time": "10:00", "end_time": "13:00"},
        {"order_id": "WO-11", "tech_id": "T4", "day": "Day1", "start_time": "10:30", "end_time": "13:00"},
        {"order_id": "WO-12", "tech_id": "T5", "day": "Day1", "start_time": "11:15", "end_time": "14:15"},
        {"order_id": "WO-13", "tech_id": "T3", "day": "Day2", "start_time": "08:00", "end_time": "11:30"},
        {"order_id": "WO-14", "tech_id": "T4", "day": "Day2", "start_time": "08:00", "end_time": "11:30"},
        {"order_id": "WO-15", "tech_id": "T2", "day": "Day1", "start_time": "14:00", "end_time": "16:00"},
        {"order_id": "WO-16", "tech_id": "T1", "day": "Day1", "start_time": "13:00", "end_time": "15:00"},
    ]
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    (ws / "roster.json").write_text(
        json.dumps(REFERENCE_ROSTER, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
