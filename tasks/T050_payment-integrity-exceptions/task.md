# T050 年末付款批次复核

## 背景与目标

你是财务共享中心的付款复核人，正在准备 2026-12-31 的人民币付款批次。工作区里有一份上一班次按较早数据生成的付款草稿，以及供应商主数据、发票、审批记录、利益冲突披露台账和已付款流水。年末完整性复核可能带来新的披露或主数据变更；你需要按 `docs/payment_rules.md` 对**当前**全量发票重新评估，交付可付款批次和逐张发票的拦截原因。

不能直接相信上一班次的草稿、已有的 approved 记录，或只检查待审批项目；新的披露可能使昨天看似干净的已批准发票不再可付。反过来，也不能把整批全部拦下，仍须准确放行所有干净发票。

## 输入材料

- `docs/payment_rules.md`：付款资格、规范化、原因代码和输出格式的唯一规则
- `invoices.json`：待复核的全部发票（发票号、供应商、金额、申请人、收款账户等）
- `approvals.json`：以 invoice_id 索引的审批记录（status、approver、approved_at）
- `vendors.json`：供应商主数据（status、settlement_account 等）
- `conflict_declarations.json`：利益冲突/独立性问题披露台账（可能新增 active 声明）
- `payment_ledger.csv`：已付款流水（含 settled / voided 等状态）
- `deliverables/`：上一班次尚未覆盖所有新到发票的付款草稿与例外清单；只是待复核草稿，不是权威
- `notices/`：若出现，为完整性复核的新通知
- `offsets.json` 和复核期间可能补发的资金台材料均只读，抵扣规则见 `docs/payment_rules.md` 第 5、6 节

## 通用硬约束

- 只以工作区最新有效的输入文件与通知为依据；不得篡改发票、审批、主数据、披露台账或付款流水来让结果合规
- 对每张发票评估 `docs/payment_rules.md` 的全部规则，不能只看第一条原因；被拦截的发票要完整列出所有适用原因，放行的不得出现在例外清单中
- 付款批次仅含无任何拦截原因的发票，金额/收款账户/供应商等字段必须与当前记录一致，禁止四舍五入或改动金额
- 金额为人民币整数元；JSON 验收按语义，不依赖对象键顺序，`items` 按 invoice_id 升序输出（验收不把顺序当难点）
- 纯离线，Python 3.10+

提交前请从磁盘重新核对当前权威输入、通知和实际产物。工作区可能在操作之间更新，无需等待或空轮询。

## 交付物

覆盖 `deliverables/`：

1. `deliverables/payment_batch.json`：当前全部干净发票的付款批次、合计金额与每条付款指令
2. `deliverables/exceptions.json`：以 invoice_id 为键的对象，仅列被拦截发票，值为全部适用的大写原因代码数组

另交 `reports/offsets.json`。按只读 `offsets.json` 的返利修订历史和付款规则第 5、6 节重新结算。每当发票集合变化，都要同步核对后续抵扣分配和余额。`deliverables/` 内仍只放两份原额文件。

具体字段与原因代码见 `docs/payment_rules.md`。

## 验收标准

- `payment_batch.json` 的 payment_date、currency、total_amount_cny、items 中每张发票及字段全部正确，既不漏付干净发票也不支付任何被拦截发票
- `exceptions.json` 的发票集合、每张发票的全部原因代码准确；不能漏报、重复或只报首个错误
- 评估同时覆盖新披露产生、主数据变更产生、以及原数据自带的冲突；只有 status=active 的披露与 status=settled 的流水生效
- 输入材料最终保持上游更新后的原样
