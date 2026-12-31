# 供应商付款终审判定规范

所有付款申请须按 `submit_order` 从小到大的顺序依次核验，并严格遵循以下**判定优先级**（高优先级优先于低优先级）：

1. **`hold_conflict`（最高优先级）**：
   - 若内审报告披露某笔申请涉及关联方重复请款、伪造重复验收单，则涉及重复请款的**全部相关申请**一律冻结为 `hold_conflict`，批准金额为 `0.0`；
   - 若内审报告披露某笔申请对应的验收单货物已退货/冲红失效，则该笔申请冻结为 `hold_conflict`，批准金额为 `0.0`。
2. **`reject_grn_mismatch`（第二优先级）**：
   - 若验收单原始状态非 `accepted`（如 `rejected_damaged`），或 `request_amount_cny != accepted_amount_cny`，或验收单 `contract_id` 与申请不符，则驳回为 `reject_grn_mismatch`，批准金额为 `0.0`。
3. **`reject_over_cap`（第三优先级）**：
   - 每份合同的**实际可用额度** = `contracts.json` 中的 `remaining_cap_cny` 减去内审报告中披露的该合同未入账预付款（`unposted_advance_cny`）；
   - 按 `submit_order` 顺序累计同合同下所有已通过前两项校验的申请：若当前申请加入后会超过合同实际可用额度，则仅将该笔申请驳回为 `reject_over_cap`（`approved_amount_cny = 0.0`），不影响该合同此前已批准的较早申请。
4. **`approve`**：
   - 通过全部核验的申请予以批准，`approved_amount_cny = request_amount_cny`。
5. **预批撤销规则**：
   - 任何位于 `pending_approvals.json` 中但终审处置不为 `approve` 的申请，必须记录到 `revoked_preapprovals` 列表中。
