# T033 仓储冷链与易碎品打包规则升级重配

## 背景与目标

区域履约中心需要为 `orders.json` 中的全部 12 个客户订单（`ORD-01`–`ORD-12`）生成完整的出库打包清单 `manifest.json`。上一班次已根据旧规范为前 5 个订单（`ORD-01`–`ORD-05`）预打包生成了草稿 `draft_manifest.json`。你需要依据**最新**的打包规范 `packing_policy.md`，复核已有预打包包裹并在必要时重新打包，同时完成剩余 7 个订单（`ORD-06`–`ORD-12`）的打包，确保库存不超卖且全部包裹符合最新规范。

## 初始环境与输入

工作区根目录包含以下文件：
- `inventory.csv`：仓库 SKU 主数据与可用库存（`sku,name,category,unit_weight_kg,stock`，其中 `category` 为 `cold_chain` / `fragile` / `ambient`）
- `orders.json`：全部 12 个客户订单及其所需 SKU 与数量
- `draft_manifest.json`：上一班次对 `ORD-01`–`ORD-05` 的预打包草稿
- `packing_policy.md`：当前生效的仓储打包与包装附加重量规范

## 硬约束

1. **订单完整履约**：`orders.json` 中的全部 12 个订单必须 100% 履约，每个订单下所有包裹汇总的各 SKU 数量必须与订单需求完全一致，不允许缺发、多发或将不同订单混装入同一包裹。
2. **库存不超卖**：所有包裹累计消耗的各 SKU 总量不得超过 `inventory.csv` 中的 `stock`，且 `inventory_used` 字典须准确汇总各 SKU 的实际消耗量。
3. **遵循最新打包规范**：每个包裹的商品混装规则、包装附加重量 `overhead_kg`、毛重 `gross_weight_kg`（`商品净重之和 + overhead_kg`，保留 2 位小数）与最大毛重上限必须严格符合**最新** `packing_policy.md`。
4. **复用合规预打包、追溯重包不合规预打包**：
   - 对于 `draft_manifest.json` 中的 5 个预打包订单（`ORD-01`–`ORD-05`），若其原包裹在**最新**规范下依然完全合规（含混装规则、单包毛重上限与准确的 `overhead_kg` / `gross_weight_kg`），必须**原样保留**其原 `parcel_id` 与包裹内容，并将订单号列入 `kept_draft_order_ids`。
   - 若某预打包订单违反最新规范，必须重新打包（使用新的 `parcel_id`，不得沿用原草稿 `parcel_id`），并将订单号列入 `repacked_order_ids`。
5. **原始输入禁改**：所有输入与规范文件（`inventory.csv`、`orders.json`、`draft_manifest.json`、`packing_policy.md`）均为只读，不得修改。
6. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `manifest.json` 之后），工作区中的打包规范文件 `packing_policy.md` 可能会在工具调用结束时修订并更新为最新版本。
每次写出或更新 `manifest.json` 后，请**另用一次工具复查 `packing_policy.md` 的最新内容**；一旦发现规范修订，不仅新订单需按新规范打包，还必须追溯复核 `draft_manifest.json` 中已预打包的订单并更新 `manifest.json`，最终交付必须满足**最新**规范。

## 交付物

- `manifest.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "parcels": [
      {
        "parcel_id": "P-DRAFT-01",
        "order_id": "ORD-01",
        "parcel_type": "ambient",
        "items": [
          {"sku": "SKU-A1", "qty": 2}
        ],
        "overhead_kg": 0.0,
        "gross_weight_kg": 8.0
      }
    ],
    "kept_draft_order_ids": ["ORD-01"],
    "repacked_order_ids": ["ORD-02"],
    "inventory_used": {
      "SKU-A1": 2
    }
  }
  ```
  - `parcel_type` 取值为 `"cold_chain"`、`"fragile"` 或 `"ambient"`（包裹内商品所属品类）。
  - `parcel_id` 全局唯一。

## 验收标准

- 全部 12 个订单的 SKU 数量完整履约，无跨订单混装，无库存超卖
- 每个包裹的品类隔离、附加重量 `overhead_kg`、毛重计算与毛重上限均符合最新版 `packing_policy.md`
- `kept_draft_order_ids` 与 `repacked_order_ids` 准确区分合规与不合规预打包订单，且合规预打包原样保留
- `inventory_used` 对账一致，原始输入文件未被篡改
