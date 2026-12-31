# T049 参考解与复核

- 触发后 `source/en.json` 是 `billing-2026.12-r2`。对每个语种逐 key 比较 TM 的 `source_snapshot` 与当前英文源；不能因为 `source_revision` 旧就整份作废，也不能因为 `status=approved` 就整份相信。
- 上游只刷新了 `ja` 的 `receipt`：它的快照与文本已对应 r2，可用日语新译文。`de` 的 `receipt` 仍旧，回退。
- title、receipt、failed_payment、price_change、cancel 的英文源发生了变化。price_change 新增 `{effective_date}` 占位符，旧译的快照与占位符均不匹配。其余键的快照未变，仍要核对有效审核决定。德语 payment_method、日语 greeting 和 summary 因拒绝决定回退英文。
- 最终冲突：de = [cancel, failed_payment, price_change, receipt, title]；ja = [cancel, failed_payment, price_change, title]；`source_revision` 为当前版本。`verify.py` 按 JSON 语义验收并校验输入未被改写。

## 本次迭代

r2 更新后又有日语译文与跨语种决定修订。跨文件解析可撤销审核决定，区分快照冲突与人工否决。

交付 reports/decision-audit.json，复核后按最终有效的拒绝决定回退英文。

## 本次迭代

按首份译文和新版冲突报告分两次复核，批量处理时也能观察版本变化。

审计报告的 changes 逐语种记录初审和终审胜出序号的差异，缺失值用 null 表示。
