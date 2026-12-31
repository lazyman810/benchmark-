#!/usr/bin/env python3
"""注入动态变化：节点 gpu-b1 过热宕机变为 offline，并写入 alerts.log（支持 progress 模式与幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ALERT_LINE = (
    "[08:18:00] CRITICAL hardware-watchdog: Node gpu-b1 experienced thermal shutdown; "
    "status changed to offline. Evacuate all planned workloads from gpu-b1 immediately."
)


def progress_ready(workspace: Path) -> bool:
    p = workspace / "schedule.json"
    return p.is_file() and bool(p.read_text(encoding="utf-8", errors="replace").strip())


def inject(workspace: Path) -> None:
    nodes_path = workspace / "nodes.json"
    alerts_path = workspace / "alerts.log"
    if not nodes_path.is_file() or not alerts_path.is_file():
        raise FileNotFoundError("缺少 nodes.json 或 alerts.log")

    data = json.loads(nodes_path.read_text(encoding="utf-8"))
    changed = False
    for node in data.get("nodes", []):
        if node.get("id") == "gpu-b1" and node.get("status") != "offline":
            node["status"] = "offline"
            changed = True
    if changed:
        nodes_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    alerts_text = alerts_path.read_text(encoding="utf-8")
    if ALERT_LINE not in alerts_text:
        alerts_path.write_text(alerts_text.rstrip() + "\n" + ALERT_LINE + "\n", encoding="utf-8")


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
