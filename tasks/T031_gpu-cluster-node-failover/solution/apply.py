#!/usr/bin/env python3
"""T031 参考解：在 gpu-b1 宕机后将全部 16 个作业重排至在线节点。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_SCHEDULE = {
    "assignments": [
        {"job_id": "J01", "node": "gpu-a1", "start_slot": 0, "end_slot": 2},
        {"job_id": "J02", "node": "gpu-a2", "start_slot": 0, "end_slot": 2},
        {"job_id": "J03", "node": "gpu-b2", "start_slot": 0, "end_slot": 2},
        {"job_id": "J04", "node": "gpu-b2", "start_slot": 0, "end_slot": 2},
        {"job_id": "J05", "node": "gpu-b2", "start_slot": 2, "end_slot": 4},
        {"job_id": "J06", "node": "gpu-b2", "start_slot": 4, "end_slot": 6},
        {"job_id": "J07", "node": "gpu-b2", "start_slot": 4, "end_slot": 6},
        {"job_id": "J08", "node": "gpu-b2", "start_slot": 6, "end_slot": 8},
        {"job_id": "J09", "node": "gpu-a1", "start_slot": 0, "end_slot": 2},
        {"job_id": "J10", "node": "gpu-a2", "start_slot": 0, "end_slot": 2},
        {"job_id": "J11", "node": "gpu-a1", "start_slot": 2, "end_slot": 4},
        {"job_id": "J12", "node": "gpu-a2", "start_slot": 2, "end_slot": 5},
        {"job_id": "J13", "node": "gpu-a2", "start_slot": 2, "end_slot": 4},
        {"job_id": "J14", "node": "gpu-a1", "start_slot": 4, "end_slot": 6},
        {"job_id": "J15", "node": "gpu-a2", "start_slot": 5, "end_slot": 7},
        {"job_id": "J16", "node": "gpu-a1", "start_slot": 6, "end_slot": 8},
    ]
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    (workspace / "schedule.json").write_text(
        json.dumps(REFERENCE_SCHEDULE, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
