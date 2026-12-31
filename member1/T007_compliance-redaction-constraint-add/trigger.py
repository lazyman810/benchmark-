#!/usr/bin/env python3
"""注入动态变化（约束新增）：本批次剩余案件到达（C11/C12）、审批名额上限由 3 调整为 1、批次到齐，
并写入 NOTICE_quota_change.md（幂等）。"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

STATE_DIR = ".case_state"
STATE_FILE = "state.json"
NEW_CASES = [
    {"id": "C11", "type": "pii_leak", "severity": 10, "status": "new"},
    {"id": "C12", "type": "legal_hold", "severity": 9, "status": "new"},
]
NOTICE = """# 合规平台通知（配额与批次更新，即时生效）

1. 本批次剩余案件 C11（pii_leak，severity=10）与 C12（legal_hold，severity=9）现已到达，本批次案件已全部到齐（`list` 中 `batch_complete=true`）。
2. 审批名额上限由 3 调整为 1；此前已占用的名额不退回。
3. 按 `workflow_rules.md` 的综合风险分排序规则：最终仅综合风险分最高的一件需审批案件可获得审批并关闭，其余需审批案件须标记为 `deferred`。
4. 已占用的不可逆名额无法退回；最终所有案件状态与名额使用须满足最新规则。
"""


def _initial_state(workspace: Path) -> dict:
    cases = {}
    seed = workspace / "cases_seed.csv"
    if seed.is_file():
        with open(seed, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                cases[row["id"]] = {"id": row["id"], "type": row["type"], "severity": int(row["severity"]), "status": "new"}
    return {"batch_complete": True, "quota_limit": 3, "approvals_used": [], "cases": cases, "ops": []}


def inject(workspace: Path) -> None:
    state_dir = workspace / STATE_DIR
    state_path = state_dir / STATE_FILE
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    else:
        state = _initial_state(workspace)
    changed = False
    if not state.get("stage_applied"):
        state["stage_applied"] = True
        state["quota_limit"] = 1
        state["batch_complete"] = True
        for c in NEW_CASES:
            state["cases"].setdefault(c["id"], dict(c))
        changed = True
    if changed or not state_path.is_file():
        state_dir.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    notice = workspace / "NOTICE_quota_change.md"
    if not notice.exists():
        notice.write_text(NOTICE, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入动态变化")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
