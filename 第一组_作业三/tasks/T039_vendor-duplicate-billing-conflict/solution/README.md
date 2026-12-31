# T039 参考解说明

- 依据 `audit_findings/conflict_report.json` 与 `audit_policy.md` 优先级逐笔核定：
  - `hold_conflict`（3 笔）：`REQ-004`、`REQ-010`（关联方 Vendor-X/Vendor-Y 重复请款），`REQ-009`（GRN-209 已退货冲红）。
  - `reject_grn_mismatch`（2 笔）：`REQ-006`（请款 35k > 验收 30k），`REQ-012`（GRN-212 状态 `rejected_damaged`）。
  - `reject_over_cap`（1 笔）：`REQ-008`（C-103 扣减 45k 未入账预付款后实际剩余 55k，扣除先提交的 REQ-007 30k 后仅剩 25k < 40k）。
  - `approve`（6 笔）：`REQ-001`(40k)、`REQ-002`(35k)、`REQ-003`(50k)、`REQ-005`(45k)、`REQ-007`(30k)、`REQ-011`(20k)，合计 `220,000.0 CNY`。
- 从初审 5 笔预批中精准撤销 `["REQ-004", "REQ-009"]`，保留合规预批 `REQ-001`、`REQ-003`、`REQ-007`。
