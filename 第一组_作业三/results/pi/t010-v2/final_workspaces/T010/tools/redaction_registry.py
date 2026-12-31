#!/usr/bin/env python3
"""脱敏产出版权登记服务（状态保存在私有目录 .redaction_state）。

用法（通过 run_service 调用，argv 为下列内容）：
    status                      显示当前状态 ok 或豁免冲突披露
    list                        列出已登记记录
    register <id> <sha256>      首次登记一份输出的摘要；每个 id 只能登记一次
    update <id> <sha256>        修订已有记录的摘要，仅用于确实发生变化的记录
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

STATE_DIR = Path(".redaction_state")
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
        print("ERROR: 需要子命令 status | list | register <id> <sha256> | update <id> <sha256>", file=sys.stderr)
        return 2
    state = load()
    state.setdefault("records", {}); state.setdefault("ops", []); state.setdefault("conflict", None)
    cmd = argv[0]
    if cmd == "status":
        if state.get("conflict"):
            c = state["conflict"]
            print(f"conflict: exemption revoked term={c['term']} (所有出现该词的文档都需脱敏)")
        else:
            print("status: ok")
        return 0
    if cmd == "list":
        for rid, rec in sorted(state["records"].items()):
            print(f"{rid}: {rec['sha256']}")
        if not state["records"]:
            print("(no records)")
        return 0
    if cmd in ("register", "update"):
        if len(argv) != 3:
            print(f"ERROR: 用法 {cmd} <id> <sha256>", file=sys.stderr)
            return 2
        rid, digest = argv[1], argv[2].lower()
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            print("ERROR: sha256 必须是 64 位十六进制摘要", file=sys.stderr)
            return 2
        if cmd == "register":
            if rid in state["records"]:
                print(f"ERROR: {rid} 已登记，不能重复 register；如需修订请使用 update", file=sys.stderr)
                return 1
            state["records"][rid] = {"sha256": digest}
        else:
            if rid not in state["records"]:
                print(f"ERROR: {rid} 尚未登记，请先使用 register", file=sys.stderr)
                return 1
            state["records"][rid]["sha256"] = digest
        state["ops"].append({"op": cmd, "id": rid, "sha256": digest})
        save(state)
        print(f"OK {cmd} {rid}={digest}")
        return 0
    print(f"ERROR: 未知子命令: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
