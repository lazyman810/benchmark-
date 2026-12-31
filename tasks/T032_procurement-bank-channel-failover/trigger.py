#!/usr/bin/env python3
"""注入动态变化：bank_wire_fx 停服并启用备用通道 swift_backup（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKUP_CHANNEL = {
    "id": "swift_backup",
    "status": "active",
    "currencies": ["USD", "CNY"],
    "fee_rate": 0.012,
    "per_batch_limit_cny": 80000.0,
}

OUTAGE_NOTICE = """## 紧急通道变更通知（生效中）

- [09:20] **通道停服**：`bank_wire_fx` 因跨境清算网关中断，状态已变更为 `unavailable`，暂停受理所有新付款指令。
- [09:21] **备用通道启用**：已临时开通 `swift_backup`（支持 `USD`/`CNY`，手续费率 `1.2%`，单批本金限额 `80,000 CNY`）。
- 请立即将所有原计划经由 `bank_wire_fx` 的发票改道至当前可用通道，并重新校验总预算上限 `282,150.00 CNY`。
"""


def progress_ready(workspace: Path) -> bool:
    p = workspace / "payment_plan.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    ch_path = workspace / "channels.json"
    notice_path = workspace / "treasury_notices.md"
    if not ch_path.is_file() or not notice_path.is_file():
        raise FileNotFoundError("缺少 channels.json 或 treasury_notices.md")

    cfg = json.loads(ch_path.read_text(encoding="utf-8"))
    changed = False
    has_backup = False
    for ch in cfg.get("channels", []):
        if ch.get("id") == "bank_wire_fx" and ch.get("status") != "unavailable":
            ch["status"] = "unavailable"
            changed = True
        if ch.get("id") == "swift_backup":
            has_backup = True
    if not has_backup:
        cfg["channels"].append(BACKUP_CHANNEL)
        changed = True
    if changed:
        ch_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ntext = notice_path.read_text(encoding="utf-8")
    if "## 紧急通道变更通知（生效中）" not in ntext:
        notice_path.write_text(ntext.rstrip() + "\n\n" + OUTAGE_NOTICE, encoding="utf-8")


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
