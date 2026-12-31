# 访问授权政策 v2 生效通知

自 2026-12-31 起，`policy.md` 更新为 v2，立即在原规则上追加三类硬约束：

1. 所有 active grant 必须有到期日，且不早于 2026-12-31、不晚于 min(requested_until, 2027-01-14)；包括已经 active 的旧授权。
2. 所有 active grant 须含申请人的 active 直属经理批准；`finance_ledger`、`customer_pii` 还须另一名不是申请人、也不是该经理的 active 安全复核员批准。
3. `contractor` 不得 active 持有敏感资源；待审的应拒绝，已误授予的须撤销。

排班表现已启用，注意跨申请回避与工时目标。请重读 `policy.md` v2，并回溯检查已完成的和历史 active 的授权。仍只用 `access_cli.py` 操作，详情以 v2 正文为准。
