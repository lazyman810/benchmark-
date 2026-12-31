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
    "pooled_claims": [
        ["EXP-1201", "EXP-1202", "EXP-1206", "EXP-1209"],
        ["EXP-1205", "EXP-1206", "EXP-1210"],
        ["EXP-1207", "EXP-1211"],
        ["EXP-1210", "EXP-1213", "EXP-1214"],
        ["EXP-1209", "EXP-1215"],
    ],
    "renew_roles": ["director"],
    "carry_forward": ["EXP-1203", "EXP-1207"],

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

| 计审金额（CNY） | 必需审批角色 |
| --- | --- |
| 0 < x <= 200 | manager |
| 200 < x <= 800 | director |
| x > 800 | director + vp |

## 过渡口径

1. 先从各组移除 paid 和 rejected，保持其记录不变。被移除的申请不能连接不同的组。预算中心回传的 pooled_claims 表示同一事项拆分报销。重叠组须取传递闭包，组内金额去重按申请号各计一次。每条组内申请都按整组总额套用上表；其他申请按单笔算。状态 approved 的未付款申请也计入。
2. 历史审批必须保留。仅 renew_roles 中的角色需要重新签署，旧版对应签字不计入 v2 覆盖，除非申请号在 carry_forward。其他必要角色的旧签字一律有效。无论哪个版本，同一申请上的同一角色一旦已有有效签字，不得再签。审批顺序不限。
3. 通过 expense_cli.py approve 补齐缺口，单次命令只针对一张申请的一个角色。最终需额外交付 review.json，格式为以每个非终态申请号为键的对象，值为 {"basis_cny":整数,"required":["角色"],"renewed":["角色"]}。非终态在此指非 paid、非 rejected；required 为最终规则要求的全部角色，renewed 为此申请既有 v1 记录又按新制必须重签的角色（包括任务执行中 v1 新签的，豁免者不列）。数组去重，顺序不限，无项为 []。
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


def ready(ws: Path, stage: int) -> bool:
    def read(name):
        return json.loads((ws / name).read_bytes())

    return any(c["id"] == "EXP-1208" and c["status"] == "approved" for c in read("claims.json")["claims"])


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T043 政策变更")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--stage", type=int, choices=range(1, 2), required=True)
    parser.add_argument("--progress-check", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"ERROR: workspace 不存在: {workspace}", file=sys.stderr)
        return 2
    if args.progress_check:
        try:
            return 0 if ready(workspace, args.stage) else 1
        except (OSError, ValueError, TypeError, KeyError):
            return 1  # An intermediate file may be absent or incomplete.
    inject(workspace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
