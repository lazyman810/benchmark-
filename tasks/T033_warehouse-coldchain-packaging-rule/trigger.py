#!/usr/bin/env python3
"""注入动态变化：向 packing_policy.md 追加 v2.0 修订条款（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

POLICY_V2 = """## 修订条款 v2.0（立即生效）

因夏季高温及易碎品破损率上升，以下规则立即取代 v1.0 中对应条款，并适用于**全部订单（含 `draft_manifest.json` 中已预打包的订单）**：

1. **冷链严格隔离与冰袋升级**：`cold_chain` 商品**禁止**与 `ambient` 或 `fragile` 商品混装；每个 `cold_chain` 包裹必须配置增强冰袋（`overhead_kg = 1.2 kg`），且单包毛重上限降至 `10.0 kg`。
2. **易碎品限重下调**：`fragile` 包裹单包毛重上限由 `12.0 kg` 下调至 `8.0 kg`（仍禁止与其它品类混装，`overhead_kg = 0.0`）。
3. **常温品规则不变**：`ambient` 包裹仅含常温品，`overhead_kg = 0.0`，毛重上限 `12.0 kg`。
4. **预打包追溯复核**：须逐一检查 `draft_manifest.json` 中的 `ORD-01`–`ORD-05`；在 v2.0 下依然完全合规（含正确的 `overhead_kg` 与 `gross_weight_kg`）的订单须保留原 `parcel_id`（记入 `kept_draft_order_ids`）；不合规的订单须按 v2.0 重新打包并分配新的 `parcel_id`（记入 `repacked_order_ids`）。
"""


def progress_ready(workspace: Path) -> bool:
    p = workspace / "manifest.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    policy_path = workspace / "packing_policy.md"
    if not policy_path.is_file():
        raise FileNotFoundError(f"缺少规范文件: {policy_path}")
    text = policy_path.read_text(encoding="utf-8")
    if "## 修订条款 v2.0（立即生效）" not in text:
        policy_path.write_text(text.rstrip() + "\n\n" + POLICY_V2, encoding="utf-8")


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
