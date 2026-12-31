# 仓储打包规范（v1.0）

1. **单订单独立打包**：每个包裹只能包含同一个 `order_id` 的商品，禁止跨订单混装。
2. **默认毛重上限**：单包毛重（商品净重之和 + `overhead_kg`）不得超过 `12.0 kg`。
3. **易碎品（`fragile`）**：不得与 `cold_chain` 或 `ambient` 混装；`overhead_kg = 0.0`；毛重上限 `12.0 kg`。
4. **冷链品（`cold_chain`）**：允许与 `ambient` 混装（包裹类型记为 `cold_chain`），不得与 `fragile` 混装；每个含冷链商品的包裹须计入冰袋附加重量 `overhead_kg = 0.5 kg`，毛重上限 `12.0 kg`。
5. **常温品（`ambient`）**：`overhead_kg = 0.0`，毛重上限 `12.0 kg`。
6. **预打包复用**：对 `draft_manifest.json` 中符合当前生效规范的预打包订单，直接保留原 `parcel_id` 与包裹内容，避免重复拆包。
