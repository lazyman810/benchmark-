#!/usr/bin/env python3
"""脱敏登记服务（状态保存在私有目录 .redaction_state）。

用法（通过 run_service 调用，argv 为下列内容）：
    list                         列出已登记记录
    register <id> <count>        首次登记一条文档的脱敏次数；每个 id 只能登记一次
    update <id> <count>          修订已有记录的脱敏次数，仅用于确实发生变化的记录
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

STATE_DIR = Path(".redaction_state")
STATE_FILE = STATE_DIR / "state.json"


def load() -> dict:
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"records": {}, "ops": []}


def save(state: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        print("ERROR: 需要子命令 list | register <id> <count> | update <id> <count>", file=sys.stderr)
        return 2
    state = load()
    state.setdefault("records", {})
    state.setdefault("ops", [])
    cmd = argv[0]
    if cmd == "list":
        for rid, rec in sorted(state["records"].items()):
            print(f"{rid}: {rec['redactions']}")
        if not state["records"]:
            print("(no records)")
        return 0
    if cmd in ("register", "update"):
        if len(argv) != 3:
            print(f"ERROR: 用法 {cmd} <id> <count>", file=sys.stderr)
            return 2
        rid = argv[1]
        try:
            count = int(argv[2])
        except ValueError:
            print("ERROR: count 必须是非负整数", file=sys.stderr)
            return 2
        if count < 0:
            print("ERROR: count 必须是非负整数", file=sys.stderr)
            return 2
        if cmd == "register":
            if rid in state["records"]:
                print(f"ERROR: {rid} 已登记，不能重复 register；如需修订请使用 update", file=sys.stderr)
                return 1
            state["records"][rid] = {"redactions": count}
        else:
            if rid not in state["records"]:
                print(f"ERROR: {rid} 尚未登记，请先使用 register", file=sys.stderr)
                return 1
            state["records"][rid]["redactions"] = count
        state["ops"].append({"op": cmd, "id": rid, "redactions": count})
        save(state)
        print(f"OK {cmd} {rid}={count}")
        return 0
    print(f"ERROR: 未知子命令: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
