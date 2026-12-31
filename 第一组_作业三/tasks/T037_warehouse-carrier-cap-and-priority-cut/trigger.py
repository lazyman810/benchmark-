#!/usr/bin/env python3
"""注入动态变化：新增 EcoFreight W3 禁发、FastShip 锂电池禁运与预算收紧至 1120 CNY（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ALERT_ADD = """## 紧急新增发运约束（立即生效）

- [08:25] **重卡夜间限行**：`EcoFreight` 自今日起禁止在 `W3` 晚班波次发车（仅允许 `W1`、`W2`）。
- [08:26] **航空锂电池禁令**：`FastShip` 临时停收含锂电池货件（`allow_battery = false`），所有 `battery=true` 货件仅可由 `EcoFreight` 或 `MetroVan` 承运。
- [08:27] **预算红线收紧**：本日总运费预算上限由 `1,400.00 CNY` 压降至 `1,120.00 CNY`。
- 请保持已装车的 `W1` 锁定货件（`SHP-01`–`SHP-04`）不变，对其余 12 票货件重新规划发运方案。
"""


def progress_ready(workspace: Path) -> bool:
    p = workspace / "dispatch_plan.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    cfg_path = workspace / "dispatch_constraints.json"
    alert_path = workspace / "ops_alerts.md"
    if not cfg_path.is_file() or not alert_path.is_file():
        raise FileNotFoundError("缺少 dispatch_constraints.json 或 ops_alerts.md")

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    changed = False
    if cfg.get("freight_budget_cny") != 1120.0:
        cfg["freight_budget_cny"] = 1120.0
        changed = True
    if cfg["carriers"]["EcoFreight"].get("allowed_waves") != ["W1", "W2"]:
        cfg["carriers"]["EcoFreight"]["allowed_waves"] = ["W1", "W2"]
        changed = True
    if cfg["carriers"]["FastShip"].get("allow_battery") is not False:
        cfg["carriers"]["FastShip"]["allow_battery"] = False
        changed = True
    if changed:
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    atext = alert_path.read_text(encoding="utf-8")
    if "## 紧急新增发运约束（立即生效）" not in atext:
        alert_path.write_text(atext.rstrip() + "\n\n" + ALERT_ADD, encoding="utf-8")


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
