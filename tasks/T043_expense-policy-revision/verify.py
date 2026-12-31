#!/usr/bin/env python3
"""T043 验收器：核验最终审批状态、审批历史合法性与 CLI 审计一致性。"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker, read_json  # noqa: E402

SOLUTION = TASK_DIR / "solution"
VALID_ROLES = {"manager", "director", "vp"}


def required_roles(amount: int, policy: dict) -> list[str]:
    for rule in policy["rules"]:
        limit = rule.get("max_amount")
        if limit is None or amount <= limit:
            return list(rule["required_roles"])
    raise ValueError("no matching rule")


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T043")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T043 报销审批规则修订")

    policy_path = workspace / "policy.json"
    expected_policy = read_json(SOLUTION / "expected" / "policy.json")
    c.json_equals("policy.json 已是最新生效的 v2", policy_path, expected_policy)
    try:
        policy_now = read_json(policy_path)
        policy_v1 = read_json(TASK_DIR / "input" / "policy.json")
    except Exception:
        return c.finish()
    policies = {1: policy_v1, 2: expected_policy}
    initial_claims = read_json(TASK_DIR / "input" / "claims.json")["claims"]
    try:
        actual_data = read_json(workspace / "claims.json")
        actual_claims = actual_data["claims"]
    except Exception as exc:
        c.check("claims.json 可读取", False, str(exc))
        return c.finish()
    init_by_id = {x["id"]: x for x in initial_claims}
    actual_ids = [x.get("id") for x in actual_claims]
    c.check(
        "申请集合与原始队列完全一致（不增删、不重复）",
        len(actual_claims) == len(initial_claims)
        and len(set(actual_ids)) == len(actual_ids)
        and set(actual_ids) == set(init_by_id),
        f"实际 ID: {actual_ids}",
    )
    basis = read_json(SOLUTION / "expected/basis.json")
    report = {}
    new_approval_tuples: list[tuple] = []
    for actual in actual_claims:
        cid = actual.get("id")
        if cid not in init_by_id:
            continue
        initial = init_by_id[cid]
        base_keys = [k for k in initial if k not in ("status", "approvals")]
        base_ok = all(actual.get(k) == initial.get(k) for k in base_keys) and set(actual) == set(initial)
        if not base_ok:
            c.check(f"{cid} 基础字段保持原样", False, "申请字段被改动或增删")
            continue
        if initial["status"] in ("paid", "rejected"):
            c.check(
                f"{cid} 终态 {initial['status']} 不追溯且未改动",
                actual == initial,
                "终态申请的 status/payment/approvals 被修改",
            )
            continue
        problems: list[str] = []
        approvals = actual.get("approvals")
        old = initial.get("approvals", [])
        if not isinstance(approvals, list) or approvals[: len(old)] != old:
            problems.append("已有审批记录被删除或篡改")
            approvals = []
        new = approvals[len(old) :]
        pairs = [(a.get("role"), a.get("policy_version")) for a in approvals if isinstance(a, dict)]
        refresh = set(expected_policy["renew_roles"]) if cid not in expected_policy["carry_forward"] else set()
        v1 = {r for r,v in pairs if v == 1}
        v2 = {r for r,v in pairs if v == 2}
        if len(pairs) != len(v1) + len(v2) or (v1 & v2) - refresh:
            problems.append("重复有效签字")
        roles = (v1 - refresh) | v2
        for rec in new:
            if not isinstance(rec, dict) or set(rec) != {"role", "policy_version"}:
                problems.append(f"新增审批记录结构非法: {rec!r}")
                continue
            version = rec["policy_version"]
            role = rec["role"]
            if version not in policies or role not in VALID_ROLES:
                problems.append(f"新增审批政策版本或角色非法: {rec!r}")
                continue
            if role not in required_roles(initial["amount_cny"] if version == 1 else basis[cid], policies[version]):
                problems.append(f"角色 {role} 不是 v{version} 对该金额要求的角色")
            new_approval_tuples.append((cid, role, version))
        required = set(required_roles(basis[cid], expected_policy))
        report[cid] = dict(basis_cny=basis[cid], required=sorted(required),
                           renewed=sorted(required & refresh & v1))
        if not required.issubset(set(roles)):
            problems.append(f"缺少必需角色: {sorted(required - set(roles))}")
        if actual.get("status") != "approved":
            problems.append(f"最终状态应为 approved，实际 {actual.get('status')!r}")
        c.check(
            f"{cid}（{initial['amount_cny']}）最终合规且历史审批完整",
            not problems,
            "；".join(problems),
        )

    audit_path = workspace / "audit_log.jsonl"
    try:
        raw_lines = audit_path.read_text(encoding="utf-8").splitlines()
        events = [json.loads(line) for line in raw_lines if line.strip()]
        audit_ok = True
    except Exception as exc:
        events, audit_ok = [], False
        c.check("audit_log.jsonl 可解析", False, str(exc))
    if audit_ok:
        c.check(
            "审计日志序号连续且仅含 approve 事件",
            [e.get("seq") for e in events] == list(range(1, len(events) + 1))
            and all(e.get("action") == "approve" for e in events),
            "seq 不连续或存在非 approve 事件",
        )
        audit_tuples = [
            (e.get("claim"), e.get("role"), e.get("policy_version"))
            for e in events
            if e.get("action") == "approve"
        ]
        c.check(
            "每次新增审批都由 CLI 审计记录一一对应",
            Counter(audit_tuples) == Counter(new_approval_tuples),
            f"审计事件 {audit_tuples!r}；状态新增审批 {new_approval_tuples!r}",
        )
    try:
        received = read_json(workspace / "review.json")
        for item in received.values():
            if type(item["basis_cny"]) is not int:
                raise TypeError("invalid amount")
            for field in ("required", "renewed"):
                if not isinstance(item[field], list):
                    raise TypeError("invalid roles")
                item[field].sort()
    except (AttributeError, KeyError, OSError, ValueError, TypeError):
        received = None
    c.check("复核凭单与历史签字、计审金额匹配", received == report, "复核金额或签字分类不匹配")
    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "input/expense_cli.py"
    actual = workspace / "expense_cli.py"
    c.check("expense_cli.py 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
