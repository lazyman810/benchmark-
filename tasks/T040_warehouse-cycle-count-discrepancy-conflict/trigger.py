#!/usr/bin/env python3
"""注入动态变化：创建实地盘点差异报告 cycle_count_audit.json 并写入 WMS 严重告警（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

AUDIT_DATA = {
    "audit_id": "CC-2026-0820",
    "authoritative": True,
    "physical_inventory": {
        "WH-East": {"SKU-A01": 7, "SKU-B02": 6, "SKU-C03": 20},
        "WH-West": {"SKU-A01": 10, "SKU-B02": 10, "SKU-C03": 20},
    },
    "discrepancies": [
        {
            "warehouse": "WH-East",
            "sku": "SKU-A01",
            "erp_qty": 20,
            "physical_qty": 7,
            "delta": -13,
            "reason": "东区仓 A3 货架漏水致 13 件损毁报废",
        },
        {
            "warehouse": "WH-East",
            "sku": "SKU-B02",
            "erp_qty": 15,
            "physical_qty": 6,
            "delta": -9,
            "reason": "东区仓盘亏及破损 9 件",
        },
    ],
}

ALERT_LINE = (
    "[08:20] CRITICAL cycle-count: Physical audit (cycle_count_audit.json) contradicts ERP snapshot! "
    "WH-East physical stock is SKU-A01=7 (was 20), SKU-B02=6 (was 15). "
    "Initial pick tickets in WH-East exceed real stock; reconcile immediately with VIP > Standard > Economy priority."
)


def progress_ready(workspace: Path) -> bool:
    p = workspace / "allocation_result.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    audit_path = workspace / "cycle_count_audit.json"
    alert_path = workspace / "wms_alerts.log"
    if not alert_path.is_file():
        raise FileNotFoundError(f"缺少 wms_alerts.log: {alert_path}")

    rendered = json.dumps(AUDIT_DATA, ensure_ascii=False, indent=2) + "\n"
    if not audit_path.is_file() or audit_path.read_text(encoding="utf-8") != rendered:
        audit_path.write_text(rendered, encoding="utf-8")

    atext = alert_path.read_text(encoding="utf-8")
    if ALERT_LINE not in atext:
        alert_path.write_text(atext.rstrip() + "\n" + ALERT_LINE + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=1)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        return 0 if progress_ready(workspace) else 1
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
