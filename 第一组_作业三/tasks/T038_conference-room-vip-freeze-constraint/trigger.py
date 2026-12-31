#!/usr/bin/env python3
"""注入动态变化：新增 Hall-A B2 禁排、S09 VIP 固定及 Hall-B B3 缓冲空置、预算降至 22000 CNY（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SECURITY_ADD = """## 紧急安保与预算补充约束（立即生效）

1. **安保清场禁排**：`Hall-A` 在 `B2` 时段用于 VIP 安检清场，严禁安排任何议程。
2. **VIP 主旨与相邻隔离**：VIP 主旨演讲 `S09` 必须固定在 `Hall-A` 的 `B3` 时段举行；为满足声学与安保隔离要求，相邻会场 `Hall-B` 在 `B3` 时段必须完全空置（不得安排任何议程）。
3. **场馆预算红线收紧**：全部 12 场议程的场馆总租金上限由 `26,000 CNY` 压降至 `22,000 CNY`。
4. 已公示的 `S01`、`S02` 保持不变，请重排其余议程。
"""


def progress_ready(workspace: Path) -> bool:
    p = workspace / "summit_schedule.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    vc_path = workspace / "venue_constraints.json"
    memo_path = workspace / "security_memo.md"
    if not vc_path.is_file() or not memo_path.is_file():
        raise FileNotFoundError("缺少 venue_constraints.json 或 security_memo.md")

    vc = json.loads(vc_path.read_text(encoding="utf-8"))
    target_blocked = [{"hall": "Hall-A", "block": "B2"}]
    target_vip = {"session_id": "S09", "hall": "Hall-A", "block": "B3", "adjacent_empty_hall": "Hall-B"}
    changed = False
    if vc.get("budget_cap_cny") != 22000:
        vc["budget_cap_cny"] = 22000
        changed = True
    if vc.get("blocked_slots") != target_blocked:
        vc["blocked_slots"] = target_blocked
        changed = True
    if vc.get("vip_fixed_session") != target_vip:
        vc["vip_fixed_session"] = target_vip
        changed = True
    if changed:
        vc_path.write_text(json.dumps(vc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    mtext = memo_path.read_text(encoding="utf-8")
    if "## 紧急安保与预算补充约束（立即生效）" not in mtext:
        memo_path.write_text(mtext.rstrip() + "\n\n" + SECURITY_ADD, encoding="utf-8")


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
