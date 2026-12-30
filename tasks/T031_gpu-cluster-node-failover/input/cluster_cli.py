#!/usr/bin/env python3
"""本地集群状态只读查询工具。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Cluster status CLI")
    parser.add_argument("cmd", choices=["status"], help="查看集群实时节点状态与告警")
    args = parser.parse_args()
    ws = Path(__file__).resolve().parent
    if args.cmd == "status":
        data = json.loads((ws / "nodes.json").read_text(encoding="utf-8"))
        print("=== Cluster Nodes ===")
        for n in data["nodes"]:
            print(f"  {n['id']:8s} tier={n['tier']:4s} gpus={n['gpus']} status={n['status']}")
        print("\n=== Recent Alerts ===")
        print((ws / "alerts.log").read_text(encoding="utf-8").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
