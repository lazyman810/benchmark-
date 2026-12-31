#!/usr/bin/env python3
"""索引登记与冲突披露服务（状态保存在私有目录 .conflict_state）。

用法（通过 run_service 调用，argv 为下列内容）：
    status                     显示当前状态 ok 或冲突披露（含 id/title/path）
    list                       列出已登记记录
    register <id> <title>      首次登记一条索引条目；每个 id 只能登记一次
    update <id> <title>        修订已有条目的标题，仅用于受冲突披露影响的记录
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

STATE_DIR = Path(".conflict_state")
STATE_FILE = STATE_DIR / "state.json"


def load() -> dict:
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"records": {}, "ops": [], "conflict": None}


def save(state: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        print("ERROR: 需要子命令 status | list | register <id> <title> | update <id> <title>", file=sys.stderr)
        return 2
    state = load()
    state.setdefault("records", {}); state.setdefault("ops", []); state.setdefault("conflict", None)
    cmd = argv[0]
    if cmd == "status":
        if state.get("conflict"):
            c = state["conflict"]
            print(f"conflict: id={c['id']} new_title={c['title']} new_path={c['path']}")
        else:
            print("status: ok")
        return 0
    if cmd == "list":
        for rid, rec in sorted(state["records"].items()):
            print(f"{rid}: {rec['title']}")
        if not state["records"]:
            print("(no records)")
        return 0
    if cmd in ("register", "update"):
        if len(argv) < 3:
            print(f"ERROR: 用法 {cmd} <id> <title>", file=sys.stderr)
            return 2
        rid = argv[1]; title = " ".join(argv[2:])
        if cmd == "register":
            if rid in state["records"]:
                print(f"ERROR: {rid} 已登记，不能重复 register", file=sys.stderr)
                return 1
            state["records"][rid] = {"title": title}
        else:
            if rid not in state["records"]:
                print(f"ERROR: {rid} 尚未登记，请先使用 register", file=sys.stderr)
                return 1
            state["records"][rid]["title"] = title
        state["ops"].append({"op": cmd, "id": rid, "title": title})
        save(state)
        print(f"OK {cmd} {rid}={title}")
        return 0
    print(f"ERROR: 未知子命令: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
