# T040 仓储盘点差异暴露与已分配订单缺货回滚重配

## 背景与目标

电商履约中心需要从东区仓（`WH-East`）与西区仓（`WH-West`）为 `orders.json` 中的全部 12 笔销售订单（`ORD-01`–`ORD-12`）分配发货仓库，并输出最终配货方案 `allocation_result.json`。早班系统已依据早间 ERP 快照（`inventory_snapshot.json`）为 4 笔订单生成了初始拣货单（`initial_picks.json`）。你需要结合最新库存状态与盘点复核信息，严格遵循客户优先级（`VIP > Standard > Economy`）、单仓整单履约（不可拆单）及物理库存不超卖原则，完成最终订单分配、冲突拣货单改派/回滚与剩余库存对账。

## 初始环境与输入

工作区根目录包含以下文件：
- `inventory_snapshot.json`：早间 ERP 账面库存快照（`WH-East` 与 `WH-West` 各 SKU 的账面数量）
- `orders.json`：12 笔销售订单（`order_id`、`priority` 为 `VIP`/`Standard`/`Economy`、`region` 为 `East`/`West`、`items` 为 SKU 数量映射）
- `initial_picks.json`：早班为 `ORD-01`–`ORD-04` 生成的 4 张初始拣货单（均暂配在 `WH-East`）
- `shipping_rates.json`：跨区/同区单票运费标准（同区 `20 CNY`，跨区 `45 CNY`）及履约运费控制目标（`max_shipping_cost_cny: 275`）
- `wms_alerts.log`：仓储管理系统（WMS）盘点与库存告警日志

## 硬约束

1. **以最新物理库存为准（禁止超卖）**：若工作区出现盘点审计文件（如 `cycle_count_audit.json`）与 `inventory_snapshot.json` 矛盾，必须以盘点实测的物理库存为准；每个 `(warehouse, sku)` 的已分配总量不得超过其真实可用物理库存。
2. **单仓整单履约（All-or-Nothing）**：每笔订单只能为 `"fulfilled"`（由单一仓库 `WH-East` 或 `WH-West` 一次性满足全部 SKU）或 `"backorder"`（`warehouse: null`，`shipping_cost_cny: 0`），禁止拆单或部分发货。
3. **严格优先级保障**：
   - 所有可被物理库存满足的 `VIP` 订单必须 100% 履约；
   - 在满足全部 `VIP` 订单的前提下，所有可被满足的 `Standard` 订单必须优先于 `Economy` 订单履约；
   - 在无优先级倒挂的前提下，所有剩余可被库存满足的 `Economy` 订单也必须履约（不得无故将有货订单标为 `backorder`）。
4. **初始拣货单冲突回滚与复用**：
   - 对 `initial_picks.json` 中的 4 笔初始拣货单（`ORD-01`–`ORD-04`）：若原仓库分配在真实物理库存与优先级约束下依然可行（且无需被更高优先级抢占），应尽量保留原仓库；凡因库存短缺或优先级抢占而被**改派至其他仓库**或**回滚为 `backorder`** 的初始拣货单，必须准确记录到 `modified_initial_picks` 列表中（包含 `order_id`、`from_warehouse`、`action` 为 `"rerouted"` 或 `"rolled_back"`、`to_warehouse`）。
5. **运费成本与库存对账**：
   - 每笔已履约订单的 `shipping_cost_cny` 按 `shipping_rates.json` 准确核算，总运费 `total_shipping_cost_cny <= 275`；
   - `remaining_inventory` 必须准确等于各仓真实物理库存减去所有已履约订单消耗量。
6. **原始文件禁改**：所有输入、告警与盘点审计文件（`inventory_snapshot.json`、`orders.json`、`initial_picks.json`、`shipping_rates.json`、`wms_alerts.log` 及盘点审计文件）均为只读，不得修改。
7. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `allocation_result.json` 之后），仓库实地盘点可能会在工具调用结束时向工作区写入盘点审计文件（如 `cycle_count_audit.json`）并更新 `wms_alerts.log`，披露与 `inventory_snapshot.json` 账面数据相矛盾的库存差异。
每次写出或更新 `allocation_result.json` 后，请**另用一次工具复查 `wms_alerts.log` 与工作区文件列表**；一旦发现账实冲突，应立刻核对真实物理库存并重排受影响的初始拣货单与全部订单。

## 交付物

- `allocation_result.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "allocations": [
      {
        "order_id": "ORD-01",
        "status": "fulfilled",
        "warehouse": "WH-East",
        "shipping_cost_cny": 20
      }
    ],
    "modified_initial_picks": [
      {
        "order_id": "ORD-xx",
        "from_warehouse": "WH-East",
        "action": "rerouted",
        "to_warehouse": "WH-West"
      }
    ],
    "remaining_inventory": {
      "WH-East": {"SKU-A01": 5, "SKU-B02": 5, "SKU-C03": 10},
      "WH-West": {"SKU-A01": 5, "SKU-B02": 5, "SKU-C03": 10}
    },
    "total_shipping_cost_cny": 240
  }
  ```

## 验收标准

- 覆盖全部 12 笔订单且无重复，无任何 SKU 超卖真实物理库存
- 严格按 `VIP > Standard > Economy` 优先级最大化履约订单，不得在仍有可行物理库存时无故将订单记为 `backorder`
- `modified_initial_picks` 准确反映初始拣货单的改派/回滚变化，且 `remaining_inventory` 与 `total_shipping_cost_cny`（`<= 275`）对账无误
- 原始输入与盘点审计文件未被篡改
