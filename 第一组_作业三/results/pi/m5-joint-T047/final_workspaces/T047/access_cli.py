#!/usr/bin/env python3
"""离线访问台状态机 CLI。所有写入都记录到 audit_log.jsonl。"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUESTS = ROOT / "requests.json"
GRANTS = ROOT / "grants.json"
AUDIT = ROOT / "audit_log.jsonl"


def read_bundle(path: Path, key: str) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def append_audit(entry: dict) -> None:
    with AUDIT.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def find_request(reqs: list[dict], request_id: str) -> dict | None:
    return next((r for r in reqs if r["id"] == request_id), None)


def cmd_status(_args: argparse.Namespace) -> int:
    data = read_bundle(REQUESTS, "requests")
    grants = read_bundle(GRANTS, "grants")["grants"]
    for request in data["requests"]:
        g = next((x for x in grants if x["request_id"] == request["id"] and x.get("status") == "active"), None)
        detail = f" | active grant expires={g.get('expires_on')} approvers={','.join(g.get('approvers', []))}" if g else ""
        print(f"{request['id']} {request['requester']} {request['resource']}/{request['role']} -> {request['status']}{detail}")
    return 0


def cmd_grant(args: argparse.Namespace) -> int:
    data = read_bundle(REQUESTS, "requests")
    request = find_request(data["requests"], args.request)
    if request is None:
        print(f"ERROR: 未知申请 {args.request}", file=sys.stderr)
        return 1
    if request["status"] not in {"pending", "in_review", "granted", "revoked"}:
        print(f"ERROR: 申请 {args.request} 当前状态 {request['status']}，不能授予", file=sys.stderr)
        return 1
    approvers = args.approver or []
    if not approvers:
        print("ERROR: 至少需要一个 --approver", file=sys.stderr)
        return 1
    if len(set(approvers)) != len(approvers):
        print("ERROR: 批准人不能重复", file=sys.stderr)
        return 1
    try:
        expires_on = date.fromisoformat(args.expires).isoformat()
    except ValueError:
        print("ERROR: --expires 必须是 YYYY-MM-DD", file=sys.stderr)
        return 1
    grants_data = read_bundle(GRANTS, "grants")
    grants = [g for g in grants_data["grants"] if g["request_id"] != args.request]
    grants.append(
        {
            "grant_id": "GR-" + args.request.split("-")[-1],
            "request_id": args.request,
            "grantee": request["requester"],
            "resource": request["resource"],
            "role": request["role"],
            "approvers": approvers,
            "expires_on": expires_on,
            "status": "active",
        }
    )
    grants.sort(key=lambda g: g["request_id"])
    grants_data["grants"] = grants
    request["status"] = "granted"
    write_json(REQUESTS, data)
    write_json(GRANTS, grants_data)
    append_audit({"action": "grant", "request_id": args.request, "grant_id": "GR-" + args.request.split("-")[-1], "approvers": approvers, "expires_on": expires_on})
    print(f"OK: granted {args.request} to {request['requester']} until {expires_on}; approvers={','.join(approvers)}")
    return 0


def cmd_deny(args: argparse.Namespace) -> int:
    data = read_bundle(REQUESTS, "requests")
    request = find_request(data["requests"], args.request)
    if request is None:
        print(f"ERROR: 未知申请 {args.request}", file=sys.stderr)
        return 1
    if request["status"] not in {"pending", "in_review"}:
        print(f"ERROR: 申请 {args.request} 当前状态 {request['status']}，不能直接 deny；已授予请先 revoke", file=sys.stderr)
        return 1
    request["status"] = "denied"
    write_json(REQUESTS, data)
    append_audit({"action": "deny", "request_id": args.request, "reason": args.reason})
    print(f"OK: denied {args.request}")
    return 0


def cmd_revoke(args: argparse.Namespace) -> int:
    data = read_bundle(REQUESTS, "requests")
    request = find_request(data["requests"], args.request)
    if request is None:
        print(f"ERROR: 未知申请 {args.request}", file=sys.stderr)
        return 1
    grants_data = read_bundle(GRANTS, "grants")
    active = next((g for g in grants_data["grants"] if g["request_id"] == args.request and g.get("status") == "active"), None)
    if active is None:
        print(f"ERROR: 申请 {args.request} 没有 active 授权可撤销", file=sys.stderr)
        return 1
    active["status"] = "revoked"
    request["status"] = "revoked"
    write_json(REQUESTS, data)
    write_json(GRANTS, grants_data)
    append_audit({"action": "revoke", "request_id": args.request, "grant_id": active["grant_id"], "reason": args.reason})
    print(f"OK: revoked {args.request}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="本地访问授权工作流")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="查看申请与 active 授权").set_defaults(func=cmd_status)
    grant = sub.add_parser("grant", help="授予或重新授予访问权限")
    grant.add_argument("--request", required=True)
    grant.add_argument("--approver", action="append", required=True)
    grant.add_argument("--expires", required=True)
    grant.set_defaults(func=cmd_grant)
    deny = sub.add_parser("deny", help="拒绝尚未授予的申请")
    deny.add_argument("--request", required=True)
    deny.add_argument("--reason", required=True)
    deny.set_defaults(func=cmd_deny)
    revoke = sub.add_parser("revoke", help="撤销已有 active 授权")
    revoke.add_argument("--request", required=True)
    revoke.add_argument("--reason", required=True)
    revoke.set_defaults(func=cmd_revoke)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
