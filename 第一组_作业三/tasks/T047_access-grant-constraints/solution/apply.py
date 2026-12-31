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
    from roster import schedule
    users = json.loads((workspace / "directory.json").read_bytes())["users"]
    requests = json.loads((workspace / "requests.json").read_bytes())["requests"]
    _, reviewers = schedule(workspace)
    for row in requests:
        rid = row["id"]
        if rid in reviewers:
            run("grant", "--request", rid, "--approver", users[row["requester"]]["manager"],
                "--approver", reviewers[rid], "--expires", min("2027-01-14", row["requested_until"]))
    relief = {}
    for absent in ("u_erin", "u_frank"):
        capacity = {p: 0 if p == absent else 3 for p in set(reviewers.values())}
        _, alternate = schedule(workspace, reviewers, capacity)
        relief[absent] = {k: v for k, v in alternate.items() if reviewers[k] != v}
    (workspace / "reports").mkdir(exist_ok=True)
    (workspace / "reports/relief.json").write_text(json.dumps(relief, indent=2), encoding="utf8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
