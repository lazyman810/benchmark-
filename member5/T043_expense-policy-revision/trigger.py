#!/usr/bin/env python3
"""T043：报销审批政策 v1 -> v2，追溯适用于尚未付款的申请（幂等）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

POLICY_V2 = {
    "version": 2,
    "effective_from": "2026-12-31T09:00:00+08:00",
    "currency": "CNY",
    "title": "Employee expense reimbursement approval policy (revised)",
    "supersedes": 1,
    "rules": [
        {"max_amount": 200, "required_roles": ["manager"]},
        {"max_amount": 800, "required_roles": ["director"]},
        {"max_amount": None, "required_roles": ["director", "vp"]},
    ],
}

NOTICE_REL = Path("notices/2026-12-31-expense-policy-v2.md")
NOTICE = """# 报销审批政策 v2 生效通知

- 生效时间：2026-12-31 09:00 +08:00，立即取代政策 v1
- 适用范围：所有**尚未付款**的报销申请，包括已经按 v1 标记为 approved 但 payment_status 仍为 unpaid 的申请

## v2 审批要求

| 单笔金额（CNY） | 必需审批角色 |
| --- | --- |
| 0 < x <= 200 | manager |
| 200 < x <= 800 | director |
| x > 800 | director + vp |

## 过渡口径

1. 已记录的旧审批作为历史保留，不删除、不篡改；它们仍计入已获得的审批角色。
2. 仅有存量角色不足以覆盖 v2 要求的申请，必须通过 `expense_cli.py approve` 补足缺少的角色；在补足前即使旧状态写着 approved，也不得视为合规。
3. `status=paid`（payment_status=paid）和 `status=rejected` 的申请不追溯，保持原样。
"""


def inject(workspace: Path) -> None:
    policy_path = workspace / "policy.json"
    desired = json.dumps(POLICY_V2, ensure_ascii=False, indent=2) + "\n"
    if not policy_path.is_file() or policy_path.read_text(encoding="utf-8") != desired:
        policy_path.write_text(desired, encoding="utf-8")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T043 政策变更")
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
