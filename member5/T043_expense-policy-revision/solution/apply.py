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
    for claim in claims:
        if claim["status"] in ("paid", "rejected"):
            continue
        required = required_roles(claim["amount_cny"], policy)
        present = [a["role"] for a in claim["approvals"]]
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
