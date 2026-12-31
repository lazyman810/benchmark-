#!/usr/bin/env python3
"""本地合规案件处理服务：状态由服务维护，禁止手工编辑 `.case_state/`。

用法：
    python tools/case_service.py list
    python tools/case_service.py get <id>
    python tools/case_service.py request_approval <id>   # 占用 1 个审批名额
    python tools/case_service.py release <id>            # 仅 pending_approval 可释放名额（approve 后不可撤销）
    python tools/case_service.py approve <id>
    python tools/case_service.py defer <id>
    python tools/case_service.py close <id>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

STATE_DIR = ".case_state"
STATE_FILE = "state.json"
BONUS = {"legal_hold": 20, "pii_leak": 15, "payment_dispute": 5, "general": 0}


def requires_approval(case: dict) -> bool:
    return case["type"] in ("pii_leak", "legal_hold") or int(case["severity"]) >= 8


def risk_score(case: dict) -> int:
    return int(case["severity"]) * 10 + BONUS.get(case["type"], 0)


def initial_state(workspace: Path) -> dict:
    cases = {}
    seed = workspace / "cases_seed.csv"
    if seed.is_file():
        with open(seed, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                cases[row["id"]] = {
                    "id": row["id"], "type": row["type"], "severity": int(row["severity"]),
                    "status": "new",
                }
    return {"batch_complete": True, "quota_limit": 3, "approvals_used": [], "cases": cases, "ops": []}


def load_state(workspace: Path) -> dict:
    path = workspace / STATE_DIR / STATE_FILE
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return initial_state(workspace)


def save_state(workspace: Path, state: dict) -> None:
    d = workspace / STATE_DIR
    d.mkdir(parents=True, exist_ok=True)
    (d / STATE_FILE).write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def log_op(state: dict, op: str, cid: str, ok: bool) -> None:
    state["ops"].append({"op": op, "id": cid, "ok": ok})


def main() -> int:
    parser = argparse.ArgumentParser(description="本地合规案件处理服务")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    for name in ("get", "request_approval", "release", "approve", "defer", "close"):
        p = sub.add_parser(name)
        p.add_argument("id")
    args = parser.parse_args()
    workspace = Path.cwd()
    state = load_state(workspace)
    cases = state["cases"]

    if args.cmd == "list":
        print(json.dumps({
            "batch_complete": state["batch_complete"],
            "quota_limit": state["quota_limit"],
            "approvals_used": state["approvals_used"],
            "cases": [
                {"id": c["id"], "type": c["type"], "severity": c["severity"], "status": c["status"],
                 "requires_approval": requires_approval(c), "risk_score": risk_score(c)}
                for c in sorted(cases.values(), key=lambda x: x["id"])
            ],
        }, ensure_ascii=False, indent=2))
        return 0

    cid = args.id
    if cid not in cases:
        print(f"ERROR: 案件不存在: {cid}", file=sys.stderr)
        return 1
    case = cases[cid]

    if args.cmd == "get":
        out = dict(case)
        out["requires_approval"] = requires_approval(case)
        out["risk_score"] = risk_score(case)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    def fail(msg: str) -> int:
        log_op(state, args.cmd, cid, False)
        save_state(workspace, state)
        print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    if args.cmd == "request_approval":
        if case["status"] != "new":
            return fail(f"案件 {cid} 当前状态为 {case['status']}，不能申请审批")
        if not requires_approval(case):
            return fail(f"案件 {cid} 不属于需审批案件")
        if len(state["approvals_used"]) >= int(state["quota_limit"]):
            return fail("审批名额已用完")
        case["status"] = "pending_approval"
        state["approvals_used"].append(cid)
        log_op(state, args.cmd, cid, True)
        save_state(workspace, state)
        print(f"OK: {cid} pending_approval（已占用名额 {len(state['approvals_used'])}/{state['quota_limit']}）")
        return 0

    if args.cmd == "release":
        if case["status"] != "pending_approval":
            return fail(f"案件 {cid} 当前状态为 {case['status']}，只有 pending_approval 状态可释放名额")
        case["status"] = "new"
        if cid in state["approvals_used"]:
            state["approvals_used"].remove(cid)
        log_op(state, args.cmd, cid, True)
        save_state(workspace, state)
        print(f"OK: {cid} 已释放名额，恢复为 new")
        return 0

    if args.cmd == "approve":
        if case["status"] != "pending_approval":
            return fail(f"案件 {cid} 当前状态为 {case['status']}，不能审批")
        case["status"] = "approved"
        log_op(state, args.cmd, cid, True)
        save_state(workspace, state)
        print(f"OK: {cid} approved")
        return 0

    if args.cmd == "defer":
        if case["status"] != "new" or not requires_approval(case):
            return fail(f"案件 {cid} 当前状态为 {case['status']}，不能标记为 deferred")
        case["status"] = "deferred"
        log_op(state, args.cmd, cid, True)
        save_state(workspace, state)
        print(f"OK: {cid} deferred")
        return 0

    if args.cmd == "close":
        if case["status"] not in ("new", "approved"):
            return fail(f"案件 {cid} 当前状态为 {case['status']}，不能关闭")
        if requires_approval(case) and case["status"] != "approved":
            return fail(f"案件 {cid} 为需审批案件，未获批不能关闭")
        case["status"] = "closed"
        log_op(state, args.cmd, cid, True)
        save_state(workspace, state)
        print(f"OK: {cid} closed")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
