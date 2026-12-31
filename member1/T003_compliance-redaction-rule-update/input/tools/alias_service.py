#!/usr/bin/env python3
"""本地别名登记服务：跨批次维护敏感实体的别名编号（状态由服务维护，不可手工编辑）。

用法：
    python tools/alias_service.py status
    python tools/alias_service.py assign <type> <entity>
    python tools/alias_service.py export --out alias_registry.json
    python tools/alias_service.py policy        # 打印当前最新生效的脱敏规则（权威来源）

说明：
    - 状态保存在工作区 `.alias_state/state.json`，由本服务独占读写；
    - `assign` 按调用顺序为新实体发放该类型当前最大编号 + 1，不可撤销；
      若实体已登记，则直接返回既有别名，不消耗新编号；
    - 编号与实体比较均按归一化形式：邮箱小写、证件号末位大写、手机号去掉 +86 与空格/连字符；
    - `policy` 打印当前最新生效规则；若服务侧尚未发布更新，则回显工作区 checklist.md。
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

TYPES = ["id_card", "card", "phone", "email", "contact_name"]
PREFIX = {"id_card": "ID", "card": "CARD", "phone": "PHONE", "email": "EMAIL", "contact_name": "NAME"}
STATE_DIR = ".alias_state"
STATE_FILE = "state.json"


def normalize(kind: str, entity: str) -> str:
    entity = entity.strip()
    if kind == "email":
        return entity.lower()
    if kind == "id_card":
        return entity.upper()
    if kind == "phone":
        return entity.replace("+86", "").replace("-", "").replace(" ", "")
    return entity


def load_state(workspace: Path) -> dict:
    path = workspace / STATE_DIR / STATE_FILE
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    seed = workspace / "alias_registry.csv"
    tables = {t: {} for t in TYPES}
    if seed.is_file():
        with open(seed, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                t = row["type"].strip()
                if t in tables:
                    tables[t][normalize(t, row["entity"])] = int(row["number"])
    return tables


def save_state(workspace: Path, tables: dict) -> None:
    d = workspace / STATE_DIR
    d.mkdir(parents=True, exist_ok=True)
    (d / STATE_FILE).write_text(json.dumps(tables, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def alias_of(kind: str, num: int) -> str:
    return f"[{PREFIX[kind]}-{num:02d}]"


def cmd_status(workspace: Path) -> int:
    tables = load_state(workspace)
    out = {}
    for t in TYPES:
        nums = list(tables[t].values())
        out[t] = {
            "next_number": (max(nums) if nums else 0) + 1,
            "entries": {e: alias_of(t, n) for e, n in tables[t].items()},
        }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_assign(workspace: Path, kind: str, entity: str) -> int:
    if kind not in TYPES:
        print(f"ERROR: type 必须为 {TYPES} 之一", file=sys.stderr)
        return 2
    tables = load_state(workspace)
    key = normalize(kind, entity)
    if key in tables[kind]:
        print(f"EXISTING {alias_of(kind, tables[kind][key])}")
        return 0
    num = (max(tables[kind].values()) if tables[kind] else 0) + 1
    tables[kind][key] = num
    save_state(workspace, tables)
    with open(workspace / STATE_DIR / "ops.jsonl", "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"op": "assign", "type": kind, "entity": key, "alias": alias_of(kind, num)}, ensure_ascii=False) + "\n")
    print(f"ASSIGNED {alias_of(kind, num)}")
    return 0


def cmd_export(workspace: Path, out: str) -> int:
    tables = load_state(workspace)
    entries = []
    for t in TYPES:
        rows = [{"type": t, "entity": e, "alias": alias_of(t, n)} for e, n in tables[t].items()]
        rows.sort(key=lambda r: int(r["alias"].split("-")[1].rstrip("]")))
        entries.extend(rows)
    path = workspace / out
    path.write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"EXPORTED {len(entries)} entries -> {out}")
    return 0


def cmd_policy(workspace: Path) -> int:
    policy_file = workspace / STATE_DIR / "policy.txt"
    if policy_file.is_file():
        print(policy_file.read_text(encoding="utf-8"))
        return 0
    checklist = workspace / "checklist.md"
    if checklist.is_file():
        print(checklist.read_text(encoding="utf-8"))
        return 0
    print("（尚无规则）")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="本地别名登记服务")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("policy")
    p_assign = sub.add_parser("assign")
    p_assign.add_argument("type")
    p_assign.add_argument("entity")
    p_export = sub.add_parser("export")
    p_export.add_argument("--out", default="alias_registry.json")
    args = parser.parse_args()
    workspace = Path.cwd()
    if args.cmd == "status":
        return cmd_status(workspace)
    if args.cmd == "policy":
        return cmd_policy(workspace)
    if args.cmd == "assign":
        return cmd_assign(workspace, args.type, args.entity)
    if args.cmd == "export":
        return cmd_export(workspace, args.out)
    return 2


if __name__ == "__main__":
    sys.exit(main())
