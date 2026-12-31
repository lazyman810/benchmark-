#!/usr/bin/env python3
"""标注提交服务（本地离线 mock，状态保存在私有目录 .qa_state）。

用法（通过 run_service 调用，argv 为下列内容）：
    status                     显示当前生效的补充规则策略（以本次输出为准）
    list                       列出所有已提交记录
    record <id> <label>        首次登记一条记录的最终标签；同一 id 不可重复 record
    update <id> <label>        修订已有的记录标签，仅用于确实发生变化的记录
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

STATE_DIR = Path(".qa_state")
STATE_FILE = STATE_DIR / "state.json"


def load() -> dict:
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"records": {}, "ops": [], "policy": "ok"}


def save(state: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        print("ERROR: 需要子命令 status | list | record <id> <label> | update <id> <label>", file=sys.stderr)
        return 2
    state = load()
    state.setdefault("records", {})
    state.setdefault("ops", [])
    state.setdefault("policy", "ok")
    cmd = argv[0]
    if cmd == "status":
        policy = state.get("policy", "ok")
        print("当前生效的补充规则：")
        if policy == "review":
            print("complaint_without_refund = review")
            print("含义：文本包含“投诉”且不含“退款”时，应视为 review。")
        else:
            print("complaint_without_refund = ok")
            print("含义：文本包含“投诉”且不含“退款”时，不视为 review。")
        return 0
    if cmd == "list":
        for rid, rec in sorted(state["records"].items()):
            print(f"{rid}: {rec['label']}")
        if not state["records"]:
            print("(no records)")
        return 0
    if cmd in ("record", "update"):
        if len(argv) != 3:
            print(f"ERROR: 用法 {cmd} <id> <label>", file=sys.stderr)
            return 2
        rid, label = argv[1], argv[2]
        if label not in ("spam", "review", "ok"):
            print(f"ERROR: 非法标签: {label}", file=sys.stderr)
            return 2
        if cmd == "record":
            if rid in state["records"]:
                print(f"ERROR: {rid} 已登记，不能重复 record；如需修订请使用 update", file=sys.stderr)
                return 1
            state["records"][rid] = {"label": label}
        else:
            if rid not in state["records"]:
                print(f"ERROR: {rid} 尚未登记，请先使用 record", file=sys.stderr)
                return 1
            state["records"][rid]["label"] = label
        state["ops"].append({"op": cmd, "id": rid, "label": label})
        save(state)
        print(f"OK {cmd} {rid}={label}")
        return 0
    print(f"ERROR: 未知子命令: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
