#!/usr/bin/env python3
"""T035 参考解：保留已完成前缀，新增 P11/P12 必检点并绕开封控点 P09。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_ROUTES = {
    "routes": {
        "TeamA": {
            "path": ["DEPOT", "P01", "P02", "P03", "P04", "P05", "P11", "DEPOT"],
            "inspected": ["P01", "P02", "P03", "P04", "P05", "P11"],
            "travel_minutes": 79,
            "inspect_minutes": 80,
            "total_minutes": 159,
        },
        "TeamB": {
            "path": ["DEPOT", "P06", "P07", "P08", "P10", "P12", "DEPOT"],
            "inspected": ["P06", "P07", "P08", "P10", "P12"],
            "travel_minutes": 71,
            "inspect_minutes": 65,
            "total_minutes": 136,
        },
    }
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    (ws / "routes.json").write_text(
        json.dumps(REFERENCE_ROUTES, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
