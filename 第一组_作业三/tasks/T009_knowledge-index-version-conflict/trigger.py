#!/usr/bin/env python3
"""动态变化注入（conflict-reveal）：索引服务披露 D025 版本冲突。

progress 触发：index.json、report.json 已生成且登记服务已记录全部 92 条时，
将服务私有状态中的 conflict 设为 D025 修订版本。无参数调用执行同一变化。确定性、幂等。
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path

CONFLICT = {"id": "D025", "title": "文档25：修订标题", "path": "docs/revisions/D025_v2.md"}


def progress_ready(workspace: Path) -> bool:
    if not ((workspace / "index.json").is_file() and (workspace / "report.json").is_file()):
        return False
    state_file = workspace / ".conflict_state" / "state.json"
    if not state_file.is_file():
        return False
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return len(state.get("records") or {}) >= 92


def inject(workspace: Path) -> None:
    state_dir = workspace / ".conflict_state"
    state_dir.mkdir(exist_ok=True)
    state_file = state_dir / "state.json"
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {}
    state.setdefault("records", {}); state.setdefault("ops", [])
    state["conflict"] = CONFLICT
    state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, default=0)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        return 2
    if args.progress_check:
        return 0 if progress_ready(workspace) else 1
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
