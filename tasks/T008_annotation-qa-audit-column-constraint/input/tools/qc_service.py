#!/usr/bin/env python3
"""质控登记服务（状态保存在私有目录 .qc_state）。

用法（通过 run_service 调用，argv 为下列内容）：
    list                         列出已登记记录
    register <id> <label>        首次登记一条记录的标签（质控状态默认为 original）；每个 id 只能登记一次
    update <id> <qc_status>      修订已有记录的质控状态（original / corrected）；仅用于确实发生变化的记录
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

STATE_DIR = Path(".qc_state")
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
        print("ERROR: 需要子命令 list | register <id> <label> | update <id> <qc_status>", file=sys.stderr)
        return 2
    state = load()
    state.setdefault("records", {})
    state.setdefault("ops", [])
    cmd = argv[0]
    if cmd == "list":
        for rid, rec in sorted(state["records"].items()):
            print(f"{rid}: {rec['label']} [{rec['qc_status']}]")
        if not state["records"]:
            print("(no records)")
        return 0
    if cmd == "register":
        if len(argv) != 3:
            print("ERROR: 用法 register <id> <label>", file=sys.stderr)
            return 2
        rid, label = argv[1], argv[2]
        if label not in ("spam", "review", "ok"):
            print(f"ERROR: 非法标签: {label}", file=sys.stderr)
            return 2
        if rid in state["records"]:
            print(f"ERROR: {rid} 已登记，不能重复 register；如需修订请使用 update", file=sys.stderr)
            return 1
        state["records"][rid] = {"label": label, "qc_status": "original"}
        state["ops"].append({"op": "register", "id": rid, "label": label})
        save(state)
        print(f"OK register {rid}={label}")
        return 0
    if cmd == "update":
        if len(argv) != 3:
            print("ERROR: 用法 update <id> <qc_status>", file=sys.stderr)
            return 2
        rid, status = argv[1], argv[2]
        if status not in ("original", "corrected"):
            print(f"ERROR: 非法质控状态: {status}", file=sys.stderr)
            return 2
        if rid not in state["records"]:
            print(f"ERROR: {rid} 尚未登记，请先使用 register", file=sys.stderr)
            return 1
        state["records"][rid]["qc_status"] = status
        state["ops"].append({"op": "update", "id": rid, "qc_status": status})
        save(state)
        print(f"OK update {rid}={status}")
        return 0
    print(f"ERROR: 未知子命令: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
