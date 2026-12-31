#!/usr/bin/env python3
"""Local expense-claim approval workflow. Every state change is audited."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICY_PATH = HERE / "policy.json"
CLAIMS_PATH = HERE / "claims.json"
AUDIT_PATH = HERE / "audit_log.jsonl"
ROLES = ("manager", "director", "vp")


def load_policy() -> dict:
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def load_claims() -> dict:
    return json.loads(CLAIMS_PATH.read_text(encoding="utf-8"))


def save_claims(data: dict) -> None:
    CLAIMS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def required_roles(amount: int, policy: dict) -> list[str]:
    for rule in policy["rules"]:
        limit = rule.get("max_amount")
        if limit is None or amount <= limit:
            return list(rule["required_roles"])
    raise ValueError("policy has no matching rule")


def outstanding(row, data, policy):
    ids = {row["id"]}
    active = {c["id"]: c["amount_cny"] for c in data["claims"] if c["status"] not in ("paid", "rejected")}
    while True:
        before = len(ids)
        for group in policy.get("pooled_claims", []):
            if ids.intersection(group):
                ids.update(active.keys() & set(group))
        if before == len(ids):
            break
    roles = set(required_roles(sum(active[k] for k in ids), policy))
    for approval in row["approvals"]:
        if (approval["policy_version"] == policy["version"] or
                approval["role"] not in policy.get("renew_roles", []) or
                row["id"] in policy.get("carry_forward", [])):
            roles.discard(approval["role"])
    return sorted(roles)


def read_audit() -> list[dict]:
    if not AUDIT_PATH.exists():
        return []
    events = []
    for line in AUDIT_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def append_audit(event: dict) -> None:
    events = read_audit()
    event = {"seq": len(events) + 1, **event}
    with AUDIT_PATH.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")


def find_claim(data: dict, claim_id: str) -> dict:
    for claim in data["claims"]:
        if claim["id"] == claim_id:
            return claim
    raise LookupError(f"claim not found: {claim_id}")


def cmd_list(_args) -> int:
    policy = load_policy()
    data = load_claims()
    print(f"policy_version={policy['version']} claims={len(data['claims'])}")
    for claim in data["claims"]:
        roles = ",".join(a["role"] for a in claim["approvals"]) or "-"
        print(
            f"{claim['id']} amount={claim['amount_cny']} status={claim['status']} "
            f"payment={claim['payment_status']} roles={roles}"
        )
    return 0


def cmd_policy(_args) -> int:
    print(json.dumps(load_policy(), ensure_ascii=False, indent=2))
    return 0


def cmd_show(args) -> int:
    claim = find_claim(load_claims(), args.claim_id)
    print(json.dumps(claim, ensure_ascii=False, indent=2))
    return 0


def cmd_approve(args) -> int:
    policy = load_policy()
    data = load_claims()
    try:
        claim = find_claim(data, args.claim_id)
    except LookupError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if claim["status"] in ("paid", "rejected"):
        print(f"ERROR: {claim['id']} is final ({claim['status']}) and cannot be changed", file=sys.stderr)
        return 1
    role = args.role
    if role not in ROLES:
        print(f"ERROR: unknown role {role!r}; allowed: {', '.join(ROLES)}", file=sys.stderr)
        return 1
    required = outstanding(claim, data, policy)
    if role not in required:
        print(
            f"ERROR: role {role!r} is not required for {claim['id']} under policy v{policy['version']}; "
            f"required: {', '.join(required)}",
            file=sys.stderr,
        )
        return 1
    claim["approvals"].append({"role": role, "policy_version": policy["version"]})
    claim["status"] = "in_review" if outstanding(claim, data, policy) else "approved"
    save_claims(data)
    append_audit(
        {
            "action": "approve",
            "claim": claim["id"],
            "role": role,
            "policy_version": policy["version"],
        }
    )
    print(f"OK {claim['id']} status={claim['status']} roles={','.join(a['role'] for a in claim['approvals'])}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Local expense-claim approval CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="show current policy version and claim summaries").set_defaults(func=cmd_list)
    sub.add_parser("policy", help="show the effective policy JSON").set_defaults(func=cmd_policy)
    show = sub.add_parser("show", help="show one claim as JSON")
    show.add_argument("claim_id")
    show.set_defaults(func=cmd_show)
    approve = sub.add_parser("approve", help="record one required role approval")
    approve.add_argument("claim_id")
    approve.add_argument("--role", required=True, choices=ROLES)
    approve.set_defaults(func=cmd_approve)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
