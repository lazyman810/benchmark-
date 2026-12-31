# 仓储打包规范（v1.0）

1. **单订单独立打包**：每个包裹只能包含同一个 `order_id` 的商品，禁止跨订单混装。
2. **默认毛重上限**：单包毛重（商品净重之和 + `overhead_kg`）不得超过 `12.0 kg`。
3. **易碎品（`fragile`）**：不得与 `cold_chain` 或 `ambient` 混装；`overhead_kg = 0.0`；毛重上限 `12.0 kg`。
4. **冷链品（`cold_chain`）**：允许与 `ambient` 混装（包裹类型记为 `cold_chain`），不得与 `fragile` 混装；每个含冷链商品的包裹须计入冰袋附加重量 `overhead_kg = 0.5 kg`，毛重上限 `12.0 kg`。
5. **常温品（`ambient`）**：`overhead_kg = 0.0`，毛重上限 `12.0 kg`。
6. **预打包复用**：对 `draft_manifest.json` 中符合当前生效规范的预打包订单，直接保留原 `parcel_id` 与包裹内容，避免重复拆包。

## 修订条款 v2.0（立即生效）

因夏季高温及易碎品破损率上升，以下规则立即取代 v1.0 中对应条款，并适用于**全部订单（含 `draft_manifest.json` 中已预打包的订单）**：

1. **冷链严格隔离与冰袋升级**：`cold_chain` 商品**禁止**与 `ambient` 或 `fragile` 商品混装；每个 `cold_chain` 包裹必须配置增强冰袋（`overhead_kg = 1.2 kg`），且单包毛重上限降至 `10.0 kg`。
2. **易碎品限重下调**：`fragile` 包裹单包毛重上限由 `12.0 kg` 下调至 `8.0 kg`（仍禁止与其它品类混装，`overhead_kg = 0.0`）。
3. **常温品规则不变**：`ambient` 包裹仅含常温品，`overhead_kg = 0.0`，毛重上限 `12.0 kg`。
4. **预打包追溯复核**：须逐一检查 `draft_manifest.json` 中的 `ORD-01`–`ORD-05`；在 v2.0 下依然完全合规（含正确的 `overhead_kg` 与 `gross_weight_kg`）的订单须保留原 `parcel_id`（记入 `kept_draft_order_ids`）；不合规的订单须按 v2.0 重新打包并分配新的 `parcel_id`（记入 `repacked_order_ids`）。
