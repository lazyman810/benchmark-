# T049 参考解与复核

- 触发后 `source/en.json` 是 `billing-2026.12-r2`。对每个语种逐 key 比较 TM 的 `source_snapshot` 与当前英文源；不能因为 `source_revision` 旧就整份作废，也不能因为 `status=approved` 就整份相信。
- 上游只刷新了 `ja` 的 `receipt`：它的快照与文本已对应 r2，可用日语新译文。`de` 的 `receipt` 仍旧，回退。
- 实质改动的 key：title、receipt、failed_payment、price_change、cancel。其余 greeting、summary、payment_method、tax、help 的旧快照未变，继续使用 approved 译文。price_change 新增 `{effective_date}` 占位符，旧译不仅快照不符，占位符也不符；按规则回退当前英文。
- 最终冲突：de = [cancel, failed_payment, price_change, receipt, title]；ja = [cancel, failed_payment, price_change, title]；`source_revision` 为当前版本。`verify.py` 按 JSON 语义验收并校验输入未被改写。
