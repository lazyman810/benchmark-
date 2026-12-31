# 报销审批政策 v2 生效通知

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
