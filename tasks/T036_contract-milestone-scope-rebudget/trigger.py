#!/usr/bin/env python3
"""注入动态变化：变更单 CO-01 取消 D4(M07/M08) 并新增合规交付物 D7(M11) 与 D8(M12)（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

NEW_MILESTONES = [
    {
        "milestone_id": "M11",
        "deliverable": "D7",
        "vendor": "V2",
        "amount_cny": 105000.0,
        "in_progress": False,
        "earliest_quarter": "Q3",
        "due_quarter": "Q3",
        "depends_on": ["M04"],
        "scope_status": "active",
    },
    {
        "milestone_id": "M12",
        "deliverable": "D8",
        "vendor": "V1",
        "amount_cny": 115000.0,
        "in_progress": False,
        "earliest_quarter": "Q3",
        "due_quarter": "Q4",
        "depends_on": ["M11"],
        "scope_status": "active",
    },
]

CO_NOTICE = """## 变更单 CO-01（v2.0 立即生效）

- **取消交付物 D4（旧报表模块，供应商 V3）**：`M07` 与 `M08` 的 `scope_status` 均调整为 `cancelled`。按合同条款：`M07` 已处于 `in_progress=true`，须按 V3 `15%` 解约费率在 `Q2` 结算违约金 `15,000 CNY`（`status="cancelled_with_fee"`）；`M08` 尚未启动（`in_progress=false`），违约金为 `0`（`status="cancelled"`，`scheduled_quarter=null`）。
- **新增强制合规交付物**：
  - `D7`（审计日志引擎，供应商 V2）：里程碑 `M11`，金额 `105,000 CNY`，依赖 `M04`，窗口 `Q3–Q3`。
  - `D8`（全链路加密升级，供应商 V1）：里程碑 `M12`，金额 `115,000 CNY`，依赖 `M11`，窗口 `Q3–Q4`。
- 请重新平衡 `Q2–Q4` 排期，确保各季度现金流上限与 `1,150,000 CNY` 年度总预算不超支。
"""


def progress_ready(workspace: Path) -> bool:
    p = workspace / "revised_budget_plan.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    scope_path = workspace / "scope_target.json"
    log_path = workspace / "change_log.md"
    if not scope_path.is_file() or not log_path.is_file():
        raise FileNotFoundError("缺少 scope_target.json 或 change_log.md")

    scope = json.loads(scope_path.read_text(encoding="utf-8"))
    changed = False
    if scope.get("revision") != "v2.0":
        scope["revision"] = "v2.0"
        changed = True
    existing_ids = set()
    for m in scope.get("milestones", []):
        existing_ids.add(m["milestone_id"])
        if m["milestone_id"] in ("M07", "M08") and m.get("scope_status") != "cancelled":
            m["scope_status"] = "cancelled"
            changed = True
    for nm in NEW_MILESTONES:
        if nm["milestone_id"] not in existing_ids:
            scope["milestones"].append(nm)
            changed = True
    if changed:
        scope_path.write_text(json.dumps(scope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ltext = log_path.read_text(encoding="utf-8")
    if "## 变更单 CO-01（v2.0 立即生效）" not in ltext:
        log_path.write_text(ltext.rstrip() + "\n\n" + CO_NOTICE, encoding="utf-8")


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
