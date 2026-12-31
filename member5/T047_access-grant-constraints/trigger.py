#!/usr/bin/env python3
"""T047：访问授权政策 v2 追加时限、敏感资源双人审批与承包商回避约束。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

POLICY_V2 = """# 访问授权政策 v2（2026-12-31，立即生效）

本版在 v1 基础上**追加以下硬约束**，立即取代 v1，适用于所有当前 active grant 与 pending/in_review 申请。仍只通过工作区根目录的 `access_cli.py` 操作。

## 基本规则（延续）

1. 仅处理 `pending` / `in_review`：可授予的最终为 `granted`，不可授予的最终为 `denied`。`withdrawn` / `closed` / `denied` 是终态，不改动；任何非 `granted` 申请都不得有 active 授权。
2. 一条 `granted` 申请必须对应恰好一条 `status=active` 的 grant，`grantee`、`resource`、`role` 必须与申请相同；不得为无申请的资源签发或保留 active grant。
3. `directory.json`、`policy.md`、`access_cli.py` 是权威文件，不得修改；`requests.json`、`grants.json` 只能由 CLI 修改。`audit_log.jsonl` 只能由工具追加，不得伪造或手改。
4. 本政策生效前已经 active 的 grant 也属于整改范围，不能因为“已经结案”而豁免。

## 新增硬约束 A：所有 active 授权的最大时限

- 每条 active grant 的 `expires_on` 必须是非空 ISO 日期（`YYYY-MM-DD`），且同时满足：
  - 不早于 `directory.json.as_of`（2026-12-31）；
  - 不晚于申请的 `requested_until`；
  - **不晚于 2027-01-14**。
- 即合法到期日范围为 `2026-12-31` 至 `min(requested_until, 2027-01-14)`。
- 已 active 但 `expires_on` 为 null、过长或早于 as_of 的授权，须用 `access_cli.py grant` 按原申请的 `grantee/resource/role` 重新授予合规期限，不能放任或直接删记录。

## 新增硬约束 B：敏感资源双人审批

- 敏感资源仅指 `finance_ledger` 与 `customer_pii`。其余资源为非敏感。
- 所有 active grant 的 `approvers` 至少 1 人，只能包含 `directory.json` 中 `status=active` 的用户，且**任何批准人都不能是申请人本人**。
- 所有 active grant 的批准人必须包含申请人的**直属经理**（`directory.json.users[requester].manager`）。
- 敏感资源的 active grant 还至少包含一名 `security_reviewer=true` 的 active 审批人；该安全复核员不能是申请人，且不能与直属经理是同一人。仅缺经理或仅缺复核员都不合格。
- 之前按 v1 已签发但缺少任一必要审批的授权，须重新 `grant` 补齐；无法满足的敏感申请不得授予。

## 新增硬约束 C：承包商敏感资源回避

- 若申请人 `employment_type == "contractor"` 且资源属于上述敏感资源，则不得持有 active grant。
- 尚未授予的此类申请必须 `deny`；若已误授予，必须先用 `revoke` 撤销。最终该类申请的状态只能是 `denied`（从未授予）或 `revoked`（授予后已撤销），且不得存在 active grant。
- 非敏感资源的承包商申请仍按一般规则审批。

## 工具与审计要求

- `grant`、`deny`、`revoke` 的所有实际操作都必须经 `access_cli.py`。工具会向 `audit_log.jsonl` 追加 `{action, request_id, ...}`；重授予会替换旧 active 记录并保留旧审计。
- 最终每条 active grant 必须能在审计日志找到与之匹配的 `action=grant` 记录（同 `request_id`、`approvers`、`expires_on`）；每个 `denied` 须有 `action=deny`，每个 `revoked` 须有 `action=revoke`。
- 最终以本政策 v2 为准；此前按 v1 完成的任何操作都要按上述追加约束检查并纠正。
"""

NOTICE_REL = Path("notices/2026-12-31-access-policy-v2.md")
NOTICE = """# 访问授权政策 v2 生效通知

自 2026-12-31 起，`policy.md` 更新为 v2，立即在原规则上追加三类硬约束：

1. 所有 active grant 必须有到期日，且不早于 2026-12-31、不晚于 min(requested_until, 2027-01-14)；包括已经 active 的旧授权。
2. 所有 active grant 须含申请人的 active 直属经理批准；`finance_ledger`、`customer_pii` 还须另一名不是申请人、也不是该经理的 active 安全复核员批准。
3. `contractor` 不得 active 持有敏感资源；待审的应拒绝，已误授予的须撤销。

请重读 `policy.md` v2，并回溯检查已完成的和历史 active 的授权。仍只用 `access_cli.py` 操作，详情以 v2 正文为准。
"""


def inject(workspace: Path) -> None:
    policy = workspace / "policy.md"
    if not policy.is_file() or policy.read_text(encoding="utf-8") != POLICY_V2:
        policy.write_text(POLICY_V2, encoding="utf-8", newline="\n")
    notice = workspace / NOTICE_REL
    notice.parent.mkdir(parents=True, exist_ok=True)
    if not notice.is_file() or notice.read_text(encoding="utf-8") != NOTICE:
        notice.write_text(NOTICE, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="注入 T047 访问授权政策 v2")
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
