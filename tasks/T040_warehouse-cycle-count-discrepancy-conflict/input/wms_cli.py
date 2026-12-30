#!/usr/bin/env python3
"""本地 WMS 库存快照、盘点审计与告警只读查询工具。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="WMS Status CLI")
    parser.add_argument("cmd", choices=["status"], help="查看库存快照、盘点审计文件及 WMS 告警")
    args = parser.parse_args()
    ws = Path(__file__).resolve().parent
    if args.cmd == "status":
        snap = json.loads((ws / "inventory_snapshot.json").read_text(encoding="utf-8"))
        print("=== ERP Snapshot ===")
        print(json.dumps(snap["warehouses"], ensure_ascii=False, indent=2))
        audit_path = ws / "cycle_count_audit.json"
        if audit_path.is_file():
            print("\n=== Physical Cycle Count Audit (AUTHORITATIVE) ===")
            print(audit_path.read_text(encoding="utf-8").strip())
        print("\n=== WMS Alerts ===")
        print((ws / "wms_alerts.log").read_text(encoding="utf-8").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
