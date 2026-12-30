#!/usr/bin/env python3
"""T036 参考解：处理 CO-01 取消 D4(含 M07 违约金) 并纳入 D7/D8 重平衡 Q2-Q4 现金流。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REFERENCE_PLAN = {
    "milestones": [
        {"milestone_id": "M01", "deliverable": "D1", "status": "paid", "scheduled_quarter": "Q1", "amount_cny": 120000.0},
        {"milestone_id": "M02", "deliverable": "D2", "status": "paid", "scheduled_quarter": "Q1", "amount_cny": 140000.0},
        {"milestone_id": "M03", "deliverable": "D1", "status": "scheduled", "scheduled_quarter": "Q2", "amount_cny": 120000.0},
        {"milestone_id": "M04", "deliverable": "D2", "status": "scheduled", "scheduled_quarter": "Q2", "amount_cny": 100000.0},
        {"milestone_id": "M05", "deliverable": "D3", "status": "scheduled", "scheduled_quarter": "Q3", "amount_cny": 110000.0},
        {"milestone_id": "M06", "deliverable": "D3", "status": "scheduled", "scheduled_quarter": "Q4", "amount_cny": 105000.0},
        {"milestone_id": "M07", "deliverable": "D4", "status": "cancelled_with_fee", "scheduled_quarter": "Q2", "amount_cny": 15000.0},
        {"milestone_id": "M08", "deliverable": "D4", "status": "cancelled", "scheduled_quarter": None, "amount_cny": 0.0},
        {"milestone_id": "M09", "deliverable": "D5", "status": "scheduled", "scheduled_quarter": "Q4", "amount_cny": 100000.0},
        {"milestone_id": "M10", "deliverable": "D6", "status": "scheduled", "scheduled_quarter": "Q3", "amount_cny": 95000.0},
        {"milestone_id": "M11", "deliverable": "D7", "status": "scheduled", "scheduled_quarter": "Q3", "amount_cny": 105000.0},
        {"milestone_id": "M12", "deliverable": "D8", "status": "scheduled", "scheduled_quarter": "Q4", "amount_cny": 115000.0},
    ],
    "quarterly_totals": {
        "Q1": 260000.0,
        "Q2": 235000.0,
        "Q3": 310000.0,
        "Q4": 320000.0,
    },
    "annual_total_cny": 1125000.0,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    (ws / "revised_budget_plan.json").write_text(
        json.dumps(REFERENCE_PLAN, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
