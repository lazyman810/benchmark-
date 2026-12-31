#!/usr/bin/env python3
"""参考解：读取工作区当前政策，为所有未终态申请补足缺少的必需审批角色。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def required_roles(amount: int, policy: dict) -> list[str]:
    for rule in policy["rules"]:
        limit = rule.get("max_amount")
        if limit is None or amount <= limit:
            return list(rule["required_roles"])
    raise RuntimeError("no matching policy rule")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    workspace = Path(parser.parse_args().workspace).resolve()
    policy = json.loads((workspace / "policy.json").read_text(encoding="utf-8"))
    claims = json.loads((workspace / "claims.json").read_text(encoding="utf-8"))["claims"]
    report = {}
    basis = json.loads((HERE / "expected/basis.json").read_bytes())
    for claim in claims:
        if claim["status"] in ("paid", "rejected"):
            continue
        cid = claim["id"]
        required = required_roles(basis[cid], policy)
        renew = set(policy["renew_roles"]) if cid not in policy["carry_forward"] else set()
        old = {a["role"] for a in claim["approvals"] if a["policy_version"] == 1}
        present = (old - renew) | {a["role"] for a in claim["approvals"] if a["policy_version"] == 2}
        report[cid] = dict(basis_cny=basis[cid], required=sorted(required),
                           renewed=sorted(old & renew & set(required)))
        for role in required:
            if role in present:
                continue
            subprocess.run(
                [
                    sys.executable,
                    str(workspace / "expense_cli.py"),
                    "approve",
                    claim["id"],
                    "--role",
                    role,
                ],
                cwd=workspace,
                check=True,
            )
    (workspace / "review.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
