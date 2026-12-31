# T050 参考解与复核

- 不用上一班次草稿的 7 张放行结果；以触发后的 `vendors.json`、`conflict_declarations.json` 及其他当前输入重算全部 14 张发票。
- 新披露生效：m_he 对 V-104 有经济利益 → I-06、I-11 追加 `CONFLICT_OF_INTEREST`；m_zhao 与申请人 e_wang 是亲属 → I-03 追加 `CONFLICT_OF_INTEREST`（同时保留 `DUPLICATE_INVOICE`）。m_qiao 与 e_chen 的导师关系为 dismissed，m_sun 与 V-101 的旧关系为 resolved，均不算。
- 主数据变化：V-105 suspended → I-07 追加 `VENDOR_INACTIVE`；V-106 新结算账户 ACCT-116-NEW 与 I-08、I-09 发票原账户不一致 → `BANK_MISMATCH`。
- 原始冲突：I-02 与 I-03 编号规范化后同为 LC20261201；I-05 账户错误；I-09 approver=requester=e_lin；I-10 在流水有 MR7008 的 settled 记录（MR-7008 voided 流水不算）；I-12 审批仍 pending。
- 最终仅有 I-01、I-04、I-13、I-14 可付，合计 12800+48000+2760+3600=67160 元；其余 10 张的完整原因集合见 `solution/expected/exceptions.json`。`verify.py` 按 JSON 语义验收，并核查上游输入未被改写。

## 本次迭代

两次上游变更都会撤走部分已分配的返利，须从头追溯后续每笔抵扣，按修订去重并逐笔处理尾差。

保留原额付款批次，另交 reports/offsets.json，逐笔分配、未用额与最终净额应一致。

返利以最大修订为准，void 完全移除。触发补充限额后的账户净额为 45491 元。逐笔读取当时余额，所有整元余数并列时按发票号排序。

## 本次迭代

最后一轮披露附带逐笔返利限额。触顶者退出后用余额权重反复分摊，最后才分整元尾差。

按 caps.json 的单笔上限重放有效抵扣，放行原额 67160 元，抵扣后净额 45491 元。
