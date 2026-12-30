#!/usr/bin/env python3
"""园区巡检目标与调度通告只读查询工具。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspection Route CLI")
    parser.add_argument("cmd", choices=["status"], help="查看最新巡检目标与通告")
    args = parser.parse_args()
    ws = Path(__file__).resolve().parent
    if args.cmd == "status":
        targets = json.loads((ws / "mission_targets.json").read_text(encoding="utf-8"))
        print("=== Mission Targets ===")
        for t in targets:
            print(f"  {t['id']}  status={t['status']:10s} equip={t['required_equip']:8s} inspect={t['inspect_min']}m")
        print("\n=== Dispatch Bulletin ===")
        print((ws / "dispatch_bulletin.txt").read_text(encoding="utf-8").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
