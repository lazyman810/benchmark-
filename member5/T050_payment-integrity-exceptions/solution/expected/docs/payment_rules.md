# Mira 年末付款批次完整性规则

本规则适用于准备 2026-12-31 人民币（CNY）付款批次的付款复核。必须对 `invoices.json` 中的**每一张**发票都用当前最新文件评估下面全部规则，而不是只看上一班次草稿或待审批队列。输入文件反映最新快照，不得改写输入来规避规则。

所有金额均为人民币整数元（`amount_cny`）。

## 1. 原因代码

每张发票须独立检查以下七类规则；命中就加入该发票的原因集合（同一代码即使被多条记录触发也只列一次）：

1. `NOT_APPROVED`：`approvals.json` 中没有该 invoice_id 的记录，或该记录的 `status` 不等于 `"approved"`。
2. `SELF_APPROVAL`：审批记录存在，且其 `approver` 与这张发票的 `requester` 相同。
3. `CONFLICT_OF_INTEREST`：审批记录存在且有 `approver`；`conflict_declarations.json` 的 `declarations` 中至少有一条 `status=="active"` 的声明同时满足：`declaration.approver == approval.approver`，且
   - `target_type=="vendor"` 时 `target_id == invoice.vendor_id`；或
   - `target_type=="requester"` 时 `target_id == invoice.requester`。
   非 active（resolved、dismissed 等）声明不算。由披露产生的原因同样适用于此前已经 approved 的发票。
4. `VENDOR_INACTIVE`：`vendors.json` 中查不到 `invoice.vendor_id`，或该供应商当前 `status != "active"`。
5. `BANK_MISMATCH`：能查到供应商，且发票的 `pay_to_account` 与当前供应商主数据的 `settlement_account` 不完全相等。不能擅自把发票收款账户改成主数据的新账户；不一致即拦截，等重新确认/重开。
6. `DUPLICATE_INVOICE`：将发票号规范化后，同一供应商下出现多张相同编号的发票。规范化 = 仅保留 ASCII 字母与数字，再全部转大写（例如 `LC/2026/1201`、`lc 2026-1201` 都变成 `LC20261201`）。按 `(vendor_id, 规范化发票号)` 对**所有**发票计数，计数大于 1 时该组中的每一张都记此原因，即使其中某张还存在其他问题。
7. `ALREADY_PAID`：`payment_ledger.csv` 中存在一笔 `status=="settled"` 的流水，其 `vendor_id` 与发票相同、规范化 `invoice_no` 也相同。`voided` 或其他非 settled 流水不算已付款。

必须检查全部规则并列出所有命中项，不要碰到第一个原因就停。仅原因集合为空的发票才可付款。

## 2. 允许的原因代码全集

`NOT_APPROVED`, `SELF_APPROVAL`, `CONFLICT_OF_INTEREST`, `VENDOR_INACTIVE`, `BANK_MISMATCH`, `DUPLICATE_INVOICE`, `ALREADY_PAID`

## 3. 交付格式

### `deliverables/payment_batch.json`

```json
{
  "payment_date": "2026-12-31",
  "currency": "CNY",
  "total_amount_cny": 0,
  "items": [
    {
      "invoice_id": "I-xx",
      "vendor_id": "V-xxx",
      "invoice_no": "发票原号原样",
      "amount_cny": 0,
      "pay_to_account": "发票原收款账户"
    }
  ]
}
```

- `total_amount_cny` 必须等于所有放行 `items` 的 `amount_cny` 之和（整数元）。
- `items` 仅含无任何原因的发票，每条取对应发票的原始字段；建议按 `invoice_id` 升序排列（验收不依赖数组顺序）。不要加入例外发票。
- `invoice_no` 保留发票上的原始写法（不是规范化后的写法），`pay_to_account` 保留发票原值。

### `deliverables/exceptions.json`

一个以 invoice_id 为键的 JSON 对象，**仅列出至少有一个原因的发票**。每个值是包含该发票全部适用原因代码的字符串数组，建议按字典序升序，不得包含未知代码或重复项。没有被拦截的发票不得出现在此对象里（空数组也不行）。

## 4. 只读与更新

`invoices.json`、`approvals.json`、`vendors.json`、`conflict_declarations.json`、`payment_ledger.csv` 与通知反映当前快照，只能读取，不得修改。`deliverables/` 可能是使用较早快照生成的旧草稿，必须以最新数据同时重写两个交付物。

## 5. 已核准资金的抵扣与追溯

付款清单按发票**原额**输出，资金台据此另做抵扣。交付 `reports/offsets.json`，目录可自行建立。该报告必须重放只读 `offsets.json` 中的跨供应商集团返利，按本轮最终放行的发票集合从头分摊。被拦截的发票无余额，即使先前得到抵扣也要撤回重分。不得更改 payment_batch 的原额。

1. 每个 id 取最大 version 的一条记录，物理顺序无效。新版完全替换旧版；若新版为 void 则整笔不参与分摊和报告。按保留记录的 (seq, id) 升序执行。
2. 初始余额是每张放行发票的整数原额。当前记录只覆盖其 eligible 中仍有正余额的放行发票。令 S 为这些余额之和，A = min(cny, S)。若 S 为零则整笔未用。否则逐票先分配 floor(A × 当前余额 / S)，再把尚未分配的整元按 (A × 当前余额) 对 S 的余数从大到小各补 1 元，余数相同时按 invoice_id 字典序较小者优先。该笔内统一使用分摊前余额，整笔完成再扣减，未用金额不得转给别笔。
3. 报告严格为 {"credits":[{"id":"CR-X","version":2,"applied":{"I-01":100},"unused":20}],"net":{"I-01":500},"net_total":500}。示例仅展示结构。credits 顺序为执行顺序，列全有效返利，包括未分配的。applied 只列正额，net 须含所有放行发票，包括抵扣后为零的发票。全部金额为整数元。

## 6. 资金台补充限额

资金台可能在复核时补发 `caps.json`，按返利 id 列出单笔分摊上限，如 `{"CR-X":{"I-01":120}}`。没有文件、没有对应返利或对应发票时，仅受发票剩余余额限制。上限 0 表示本笔不能分给该票。上限不跨返利累计。生效后替代第 5 节第 2 条的分摊计算，报告格式不变。

对每笔有效返利独立操作。
1. 仍以本笔开始前放行发票的正余额为权重。每票可用额度为余额和该票本笔上限的较小值。本笔分配总量为返利额和所有可用额度之和的较小值，其余列为 unused。
2. 按权重计算各票对待分配总量的精确比例份额。份额达到或超过额度的票先按额度分配并退出。减去已分配额，对余下发票重复计算，直至没有触顶的票或待分配量为 0。此过程尚不取整。
3. 剩余票依第 5 节的最大余数规则分整元，余数并列按 invoice_id 升序。本笔结算完再更新各票余额，不能对已分配额再次分摊。不列零额分配。
