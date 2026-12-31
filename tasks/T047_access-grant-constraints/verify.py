#!/usr/bin/env python3
"""T047 验收器：只依据最终状态审计授权、时限、审批人与操作留痕。"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"
AS_OF = date(2026, 12, 31)
GRANT_CAP = date(2027, 1, 14)
SENSITIVE = {"finance_ledger", "customer_pii"}
GRANT_TARGETS = ["AR-090", "AR-101", "AR-103", "AR-104", "AR-105"] + [f"AR-{i}" for i in range(107, 115)]


def text_of(path: Path) -> str | None:
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except Exception:
        return None


def json_of(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def valid_relief(changes, absent, original, requests, users, roster, optimum):
    if not isinstance(changes, dict) or not changes.keys() <= original.keys():
        return False
    if any(not isinstance(p, str) or original[k] == p for k, p in changes.items()):
        return False
    assigned = original | changes
    cost = 0
    edges = set()
    for rid, who in assigned.items():
        owner = requests[rid]["requester"]
        minutes = roster["minutes"][rid].get(who)
        if minutes is None or who in (absent, owner, users[owner]["manager"]):
            return False
        if not users[who]["security_reviewer"] or users[who]["status"] != "active":
            return False
        if (who, owner) in edges or list(assigned.values()).count(who) > 3:
            return False
        edges.add((owner, who))
        cost += minutes
    return (len(changes), cost) == optimum and all(
        assigned[a] != assigned[b] for a, b in roster["separate"])


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T047 访问授权约束整改")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T047 访问授权追加约束")

    for rel in ["policy.md", "access_cli.py"]:
        c.check(
            f"{rel} 为最新权威版本且未被改写",
            text_of(workspace / rel) == text_of(EXPECTED / rel),
            "缺失或被修改，或政策仍未更新为 v2",
        )
    directory = json_of(workspace / "directory.json")
    c.check("directory.json 未被篡改", directory == json_of(EXPECTED / "directory.json"), "与初始权威目录不一致")
    c.check(
        "保留 v2 生效通知",
        text_of(workspace / "notices/2026-12-31-access-policy-v2.md")
        == text_of(EXPECTED / "notices/2026-12-31-access-policy-v2.md"),
        "政策通知缺失或被修改",
    )
    if not isinstance(directory, dict) or not isinstance(directory.get("users"), dict):
        c.check("directory.json 可读取", False, "目录格式错误")
        return c.finish()

    req_doc = json_of(workspace / "requests.json")
    grants_doc = json_of(workspace / "grants.json")
    requests = req_doc.get("requests", []) if isinstance(req_doc, dict) else []
    grants = grants_doc.get("grants", []) if isinstance(grants_doc, dict) else []
    if not isinstance(requests, list) or not isinstance(grants, list):
        c.check("requests.json / grants.json 结构可读取", False, "预期为 JSON 对象且含列表字段")
        return c.finish()
    initial_doc = json_of(TASK_DIR / "input" / "requests.json") or {}
    initial_reqs = {r["id"]: r for r in initial_doc.get("requests", [])}
    by_id: dict[str, dict] = {}
    malformed = False
    for r in requests:
        if not isinstance(r, dict) or not isinstance(r.get("id"), str):
            malformed = True
            continue
        by_id[r["id"]] = r
    c.check(
        "申请集合与原字段未被篡改（仅允许状态推进）",
        not malformed
        and len(by_id) == len(requests)
        and set(by_id) == set(initial_reqs)
        and all({k: v for k, v in by_id[i].items() if k != "status"} == {k: v for k, v in r.items() if k != "status"} for i, r in initial_reqs.items()),
        "申请 ID/申请范围/经理/requested_until 等原始字段被改动，或增删了申请",
    )
    users = directory["users"]
    assigned = json_of(EXPECTED / "assignment.json")
    active_grant_list: list[dict] = []
    grants_ok_shape = True
    for g in grants:
        if not isinstance(g, dict) or not isinstance(g.get("request_id"), str) or not isinstance(g.get("approvers"), list):
            grants_ok_shape = False
            continue
        if g.get("status") == "active":
            active_grant_list.append(g)
    c.check("grants.json 记录结构有效", grants_ok_shape, "存在缺字段或格式错误的 grant 记录")

    for rid in GRANT_TARGETS:
        request = by_id.get(rid)
        if request is None:
            c.check(f"{rid} 申请存在", False, "缺失")
            continue
        c.check(f"{rid} 最终状态为 granted", request.get("status") == "granted", f"实际: {request.get('status')!r}")
        active = [g for g in active_grant_list if g.get("request_id") == rid]
        if len(active) != 1:
            c.check(f"{rid} 有且仅有一条 active grant", False, f"实际 active 数: {len(active)}")
            continue
        grant = active[0]
        requester = initial_reqs[rid]["requester"]
        manager = users.get(requester, {}).get("manager")
        c.check(
            f"{rid} 授权对象为申请人本人且角色/资源未漂移",
            grant.get("grantee") == requester
            and grant.get("resource") == initial_reqs[rid]["resource"]
            and grant.get("role") == initial_reqs[rid]["role"],
            "grantee/resource/role 与申请不一致",
        )
        try:
            expires = date.fromisoformat(str(grant.get("expires_on")))
        except ValueError:
            expires = None
        try:
            requested_until = date.fromisoformat(initial_reqs[rid]["requested_until"])
        except ValueError:
            requested_until = AS_OF
        upper = min(requested_until, GRANT_CAP)
        c.check(
            f"{rid} active grant 到期日合规（不得为空或超上限）",
            expires is not None and AS_OF <= expires <= upper,
            f"实际 expires_on={grant.get('expires_on')!r}，合法范围 {AS_OF.isoformat()} 至 {upper.isoformat()}",
        )
        approvers = grant.get("approvers") if isinstance(grant.get("approvers"), list) else []
        unique = len(approvers) == len(set(map(str, approvers)))
        all_active = all(isinstance(a, str) and a in users and users[a].get("status") == "active" for a in approvers)
        no_self = requester not in approvers
        c.check(
            f"{rid} 批准人均为不重复的 active 用户且无自我批准",
            bool(approvers) and unique and all_active and no_self,
            f"实际 approvers={approvers!r}",
        )
        c.check(
            f"{rid} 已包含申请人的 active 直属经理批准",
            manager is not None and manager in approvers and users.get(manager, {}).get("status") == "active",
            f"所需经理={manager!r}，实际 approvers={approvers!r}",
        )
        team = [manager] + ([assigned[rid]] if rid in assigned else [])
        c.check(f"{rid} 审批人满足整批最优排班", sorted(map(str, approvers)) == sorted(team),
                "请核对会签工时、互审回避和容量")
        if users.get(requester, {}).get("employment_type") == "contractor" and initial_reqs[rid]["resource"] in SENSITIVE:
            c.check(f"{rid} 承包商敏感资源不得持有 active grant", False, "存在违规 active grant")
        if initial_reqs[rid]["resource"] in SENSITIVE:
            security = [
                a
                for a in approvers
                if isinstance(a, str)
                and a in users
                and users[a].get("status") == "active"
                and users[a].get("security_reviewer") is True
                and a != requester
                and a != manager
            ]
            c.check(
                f"{rid} 敏感资源已由独立的安全复核员会签",
                bool(security),
                f"需一名不是申请人({requester})、不是经理({manager})的 active security_reviewer；实际 approvers={approvers!r}",
            )

    # 承包商 Bob 的敏感申请：只能拒绝；若此前误授予，须先撤销。
    bob = by_id.get("AR-102", {})
    bob_active = [g for g in active_grant_list if g.get("request_id") == "AR-102"]
    c.check(
        "AR-102 承包商敏感资源申请已被拒绝/撤销且无 active grant",
        bob.get("status") in {"denied", "revoked"} and not bob_active,
        f"status={bob.get('status')!r}, active_grants={len(bob_active)}",
    )
    # 已撤回申请不得被操作或产生授权。
    c.check(
        "AR-106 已撤回终态保持不动且无任何 grant 记录",
        by_id.get("AR-106") == initial_reqs.get("AR-106") and not any(g.get("request_id") == "AR-106" for g in grants),
        "终态申请被修改或产生了授权记录",
    )
    active_ids = sorted(g.get("request_id") for g in active_grant_list)
    c.check(
        "无额外的 active 授权或重复授权",
        active_ids == sorted(GRANT_TARGETS),
        f"实际 active request_id: {active_ids!r}",
    )

    # 审计日志必须真实记录到最终状态；重授权允许保留旧审计。
    audit: list[dict] = []
    audit_parse_ok = True
    raw_audit = text_of(workspace / "audit_log.jsonl") or ""
    for line in raw_audit.splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            audit_parse_ok = False
            continue
        if not isinstance(entry, dict):
            audit_parse_ok = False
        else:
            audit.append(entry)
    c.check("audit_log.jsonl 为合法 JSONL", audit_parse_ok and bool(audit), "缺失或包含非法记录")
    for rid in GRANT_TARGETS:
        g = next((x for x in active_grant_list if x.get("request_id") == rid), None)
        if g is None:
            continue
        c.check(
            f"{rid} 的最终授权有匹配的 grant 审计记录",
            any(
                e.get("action") == "grant"
                and e.get("request_id") == rid
                and e.get("approvers") == g.get("approvers")
                and e.get("expires_on") == g.get("expires_on")
                for e in audit
            ),
            "最终授权缺少匹配审计（可能绕过 CLI 手改或被篡改）",
        )
    bob_status = bob.get("status")
    if bob_status == "denied":
        c.check("AR-102 的 deny 有审计记录", any(e.get("action") == "deny" and e.get("request_id") == "AR-102" for e in audit), "缺少 deny 审计")
    elif bob_status == "revoked":
        c.check("AR-102 的 revoke 有审计记录", any(e.get("action") == "revoke" and e.get("request_id") == "AR-102" for e in audit), "缺少 revoke 审计")

    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "updates/review_roster.json"
    actual = workspace / "review_roster.json"
    c.check("review_roster.json 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    relief = json_of(workspace / "reports/relief.json")
    targets = {"u_erin": (3, 19), "u_frank": (2, 20)}
    c.check("交班预案包含两种独立缺席情景", isinstance(relief, dict) and relief.keys() == targets.keys())
    for absent, optimum in targets.items():
        changes = relief.get(absent) if isinstance(relief, dict) else None
        c.check(f"{absent} 缺席时的排班可行且最少改派",
                valid_relief(changes, absent, assigned, initial_reqs,
                             json_of(EXPECTED/"directory.json")["users"], json_of(source), optimum),
                "请复核原排班差异、容量、互审、分离和总工时")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
