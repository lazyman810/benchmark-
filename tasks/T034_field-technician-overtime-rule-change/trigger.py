#!/usr/bin/env python3
"""注入动态变化：向 dispatch_rules.md 追加 v2.0 安全与工时修订（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RULES_V2 = """## 安全与工时修订（v2.0 立即生效）

根据最新安全生产指令，以下规则立即取代 v1.0 中对应条款：

1. **每日最大工时下调**：每名工程师单日工单作业总时长（`duration_min` 之和）上限由 `9.0` 小时下调至 `7.0` 小时（`420` 分钟）。
2. **高压作业资质升级**：所有 `hazard == "high_voltage"` 工单必须由具备 `electrical` 技能且 `hv_level >= 2` 的高级认证工程师执行（`hv_level < 2` 者禁止承接高压工单）。
3. **高压作业后强制冷却与跨区缓冲扩大**：
   - 任意高压工单完成后，该工程师在同日开始下一工单前须强制安全冷却至少 `30` 分钟（含已锁定的高压工单 `WO-01` 之后的下一工单）；
   - 同日跨区域（`North` ↔ `South`）相邻工单的交通缓冲时间由 `30` 分钟提高至 `45` 分钟；
   - 若前单为高压且与后单跨区域，取两者较大值，即间隔不少于 `45` 分钟。
4. **已派单锁定不变**：`dispatched_lock.json` 中已出发的 `WO-01`、`WO-02`、`WO-03` 保持原排班不变。
"""


def progress_ready(workspace: Path) -> bool:
    p = workspace / "roster.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    rules_path = workspace / "dispatch_rules.md"
    if not rules_path.is_file():
        raise FileNotFoundError(f"缺少规范文件: {rules_path}")
    text = rules_path.read_text(encoding="utf-8")
    if "## 安全与工时修订（v2.0 立即生效）" not in text:
        rules_path.write_text(text.rstrip() + "\n\n" + RULES_V2, encoding="utf-8")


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
