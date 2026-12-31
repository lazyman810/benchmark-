#!/usr/bin/env python3
"""参考解：按 v2 完成授权、拒绝不合格申请，并重授予历史超期授权。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    cli = workspace / "access_cli.py"

    def run(*cli_args: str) -> None:
        subprocess.run([sys.executable, str(cli), *cli_args], cwd=workspace, check=True, stdout=subprocess.DEVNULL)

    def status_of(request_id: str) -> str:
        data = json.loads((workspace / "requests.json").read_text(encoding="utf-8"))
        return next(r["status"] for r in data["requests"] if r["id"] == request_id)

    if status_of("AR-102") == "granted":
        run("revoke", "--request", "AR-102", "--reason", "v2: contractor may not hold sensitive resource")
    if status_of("AR-102") not in {"denied", "revoked"}:
        run("deny", "--request", "AR-102", "--reason", "v2: contractor may not be granted finance_ledger")

    # 非敏感：经理审批；到期日取 min(requested_until, 2027-01-14)。
    run("grant", "--request", "AR-090", "--approver", "u_omar", "--expires", "2027-01-14")
    run("grant", "--request", "AR-101", "--approver", "u_maya", "--expires", "2027-01-14")
    run("grant", "--request", "AR-104", "--approver", "u_olivia", "--expires", "2027-01-10")
    # 敏感：经理 + 一名不同的安全复核员。Erin 不能自审，选 Frank。
    run("grant", "--request", "AR-103", "--approver", "u_maya", "--approver", "u_frank", "--expires", "2027-01-14")
    run("grant", "--request", "AR-105", "--approver", "u_omar", "--approver", "u_frank", "--expires", "2027-01-14")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
