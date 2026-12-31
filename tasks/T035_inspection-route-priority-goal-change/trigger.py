#!/usr/bin/env python3
"""注入动态变化：P11/P12 升级为 mandatory，P09 封控为 cancelled（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BULLETIN_UPDATE = (
    "[09:45] 紧急目标调整：压力阀异常告警触发，P11（thermal）与 P12（acoustic）已升级为 mandatory 必检点；"
    "同时 P09 所在管廊蒸汽泄漏封控，状态改为 cancelled，严禁任何小队进入或途径 P09。"
)


def progress_ready(workspace: Path) -> bool:
    p = workspace / "routes.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    targets_path = workspace / "mission_targets.json"
    bulletin_path = workspace / "dispatch_bulletin.txt"
    if not targets_path.is_file() or not bulletin_path.is_file():
        raise FileNotFoundError("缺少 mission_targets.json 或 dispatch_bulletin.txt")

    targets = json.loads(targets_path.read_text(encoding="utf-8"))
    desired = {"P11": "mandatory", "P12": "mandatory", "P09": "cancelled"}
    changed = False
    for t in targets:
        tid = t.get("id")
        if tid in desired and t.get("status") != desired[tid]:
            t["status"] = desired[tid]
            changed = True
    if changed:
        targets_path.write_text(json.dumps(targets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    btext = bulletin_path.read_text(encoding="utf-8")
    if BULLETIN_UPDATE not in btext:
        bulletin_path.write_text(btext.rstrip() + "\n" + BULLETIN_UPDATE + "\n", encoding="utf-8")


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
