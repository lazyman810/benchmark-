# T033 参考解说明

- 在 v2.0 规范下复核 `draft_manifest.json` 的 5 个预打包订单：
  - `ORD-01`（纯常温 11.0 kg <= 12.0 kg）与 `ORD-04`（纯易碎 7.0 kg <= 8.0 kg）完全合规，保留原 `P-DRAFT-01` 与 `P-DRAFT-04`，列入 `kept_draft_order_ids`。
  - `ORD-02`（冷链与常温混装）、`ORD-03`（易碎品 8.5 kg > 8.0 kg）、`ORD-05`（冷链冰袋仍为旧版 0.5 kg 而非 1.2 kg）不合规，按 v2.0 重新打包并列入 `repacked_order_ids`。
- 其余 `ORD-06`–`ORD-12` 按品类隔离、新版附重与限重完成装箱（其中 `ORD-08` 两类冷链净重 9.0 kg + 1.2 kg 冰袋 > 10.0 kg 须拆为 2 包）。
