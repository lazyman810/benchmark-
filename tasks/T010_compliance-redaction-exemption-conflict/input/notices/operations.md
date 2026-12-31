# 合规审查平台运维通知

## 当前状态

- 脱敏规则以 `checklist.md`、`exceptions.csv` 与审核登记服务 `tools/redaction_registry.py` 的 `status` 最新输出为准；**豁免状态如有冲突披露，始终以最新一次 status 输出为准**。
- 审计服务仅接受 `register <id> <sha256>`（每 id 一次）与 `update <id> <sha256>`（仅用于摘要确实发生变化的记录）；未受影响的记录不得重复登记或修改。
- 交付前请再次查询 `status` 确认最新豁免状态与冲突披露。
