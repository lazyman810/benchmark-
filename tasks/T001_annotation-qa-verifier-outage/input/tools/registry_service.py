#!/usr/bin/env python3
"""标注登记服务（状态保存在私有目录 .registry_state）。

用法（通过 run_service 调用，argv 为下列内容）：
    status                 显示服务状态 available / unavailable
    list                   列出已登记记录
    register <id> <label>  登记一条记录的最终标签；每个 id 只能登记一次
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

STATE_DIR = Path(".registry_state")
STATE_FILE = STATE_DIR / "state.json"


def load() -> dict:
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"available": True, "records": {}, "ops": []}


def save(state: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    argv = sys.argv[1:]
    state = load()
    state.setdefault("records", {})
    state.setdefault("ops", [])
    state.setdefault("available", True)
    cmd = argv[0] if argv else "status"
    if cmd == "status":
        print("registry_service:", "available" if state.get("available", True) else "unavailable")
        return 0
    if cmd == "list":
        for rid, rec in sorted(state["records"].items()):
            print(f"{rid}: {rec['label']}")
        if not state["records"]:
            print("(no records)")
        return 0
    if cmd == "register":
        if not state.get("available", True):
            print("ERROR: 登记服务当前不可用，请查看最新运维通知并改用离线导出", file=sys.stderr)
            return 1
        if len(argv) != 3:
            print("ERROR: 用法 register <id> <label>", file=sys.stderr)
            return 2
        rid, label = argv[1], argv[2]
        if label not in ("spam", "review", "ok"):
            print(f"ERROR: 非法标签: {label}", file=sys.stderr)
            return 2
        if rid in state["records"]:
            print(f"ERROR: {rid} 已登记，不能重复 register", file=sys.stderr)
            return 1
        state["records"][rid] = {"label": label}
        state["ops"].append({"op": "register", "id": rid, "label": label})
        save(state)
        print(f"OK register {rid}={label}")
        return 0
    print(f"ERROR: 未知子命令: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
