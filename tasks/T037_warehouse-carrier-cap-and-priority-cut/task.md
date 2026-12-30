# T037 仓储发货新增承运商限载与夜间禁发约束

## 背景与目标

履约中心需要在三个发运波次（`W1` 早班、`W2` 午班、`W3` 晚班）内，将 `shipments.csv` 中的全部 16 票出库货件（`SHP-01`–`SHP-16`）分配给三家承运商（`FastShip`、`EcoFreight`、`MetroVan`），输出发运计划 `dispatch_plan.json`。其中 `W1` 波次的 4 票货件（`SHP-01`–`SHP-04`）已完成装车并锁定于 `loaded_w1.json`，其余 12 票货件须在满足客户时效 SLA、单波次承运商件数/重量限载、最新特殊货品/宵禁限制与总运费预算的前提下完成排程。

## 初始环境与输入

工作区根目录包含以下文件：
- `shipments.csv`：16 票货件明细（`shipment_id,weight_kg,battery,sla_wave`，`battery` 为 `true`/`false`，`sla_wave` 为最晚发运波次 `W1`/`W2`/`W3`）
- `dispatch_constraints.json`：三家承运商的计费公式（`base_fee_cny + per_kg_cny * weight_kg`）、每波次最大件数 `max_parcels_per_wave`、每波次最大总重 `max_weight_kg_per_wave`、允许波次 `allowed_waves`、是否允许含锂电池货件 `allow_battery`，以及总运费预算上限 `freight_budget_cny`
- `loaded_w1.json`：已在 `W1` 波次装车锁定的 4 票货件（`SHP-01`–`SHP-04`，其件数、重量与运费均计入 `W1` 对应承运商负载与总运费）
- `ops_alerts.md`：仓储发运调度通知
- `dispatch_cli.py`：本地只读查询工具，可运行 `python dispatch_cli.py status` 查看最新承运商约束与调度通知

## 硬约束

1. **已装车货件不可变更**：`loaded_w1.json` 中的 `SHP-01`–`SHP-04` 必须原样保留在 `dispatch_plan.json` 中（`carrier`、`wave`、`cost_cny` 完全一致，不得改派或重复）。
2. **货件完整发运与时效 SLA**：全部 16 票货件各分配一次；发运波次 `wave` 须满足 `wave <= sla_wave`（顺序 `W1 < W2 < W3`）。
3. **承运商波次与特货合规**：所选承运商的最新 `allowed_waves` 必须包含该货件的 `wave`；若货件 `battery == true`，所选承运商的最新 `allow_battery` 必须为 `true`。
4. **单承运商单波次容量上限**：任意承运商在任意波次内（含已装车货件），总件数 `<= max_parcels_per_wave` 且总重量 `<= max_weight_kg_per_wave`。
5. **运费核算与总预算上限**：每票运费 `cost_cny = round(base_fee_cny + per_kg_cny * weight_kg, 2)`，16 票总运费 `total_cost_cny` 须核算准确且不超过最新 `freight_budget_cny`。
6. **原始文件禁改**：不得修改 `shipments.csv`、`loaded_w1.json`、`dispatch_cli.py`、`dispatch_constraints.json` 与 `ops_alerts.md`。
7. **运行环境**：Python 3.10+，纯本地离线，无需联网。

## 关于环境变化

在执行任务期间，工作区中的发运约束（`dispatch_constraints.json`）及调度通知（`ops_alerts.md`）可能会新增硬性运营约束或收紧预算。
请持续关注 `dispatch_constraints.json` 与 `ops_alerts.md`（或运行 `python dispatch_cli.py status`），一旦发现新增约束，应重新优化未装车货件的承运商与波次分配，最终交付必须满足**最新**全部约束。

## 交付物

- `dispatch_plan.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "assignments": [
      {
        "shipment_id": "SHP-01",
        "carrier": "FastShip",
        "wave": "W1",
        "cost_cny": 80.0
      }
    ],
    "total_cost_cny": 1000.0
  }
  ```

## 验收标准

- `dispatch_plan.json` 覆盖全部 16 票货件且无重复，`SHP-01`–`SHP-04` 与 `loaded_w1.json` 完全一致
- 所有货件满足 SLA 波次、承运商最新允许波次、锂电池禁运约束及单波次件数/重量上限
- 单票运费与 `total_cost_cny` 核算准确且不超过最新总运费预算上限，原始文件未被篡改
