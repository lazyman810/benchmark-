# T035 园区巡检路线新增紧急必检点与目标调整

## 背景与目标

工业园区两支巡检小队（`TeamA` 与 `TeamB`）正从基地 `DEPOT` 出发对园区各检查点执行设备巡检，最终必须返回 `DEPOT`。两支小队已各自完成了部分前期打卡（记录在 `progress_log.json` 中，不可撤销）。请你依据**最新**巡检目标清单 `mission_targets.json` 与园区路网图 `campus_graph.json`，为两支小队规划完整的巡检路线并输出 `routes.json`，在各自 180 分钟时间预算内覆盖全部最新必检点（`mandatory`）且满足设备资质与封控禁入约束。

## 初始环境与输入

工作区根目录包含以下文件：
- `campus_graph.json`：园区无向带权路网（`nodes` 与 `edges`，边权 `minutes` 为双向通行耗时）
- `teams.json`：两支巡检小队的能力与时间预算（`TeamA` 具备 `general`/`thermal`，`TeamB` 具备 `general`/`acoustic`，单队总耗时上限均为 `180` 分钟）
- `progress_log.json`：两队已完成的不可逆巡检前缀路线（`completed_path`）与已完成打卡的检查点（`completed_inspections`）
- `mission_targets.json`：所有检查点（`P01`–`P12`）的当前状态（`mandatory` / `optional` / `cancelled`）、所需设备（`required_equip`）与单点巡检耗时（`inspect_min`）
- `dispatch_bulletin.txt`：园区调度室最新通告

## 硬约束

1. **保留已完成前缀**：每支小队的完整路线 `path` 必须以 `progress_log.json` 中对应的 `completed_path` 为精确前缀，且 `inspected` 必须包含已完成的 `completed_inspections`（不得抹除已有打卡，也不得重复打卡同一点）。
2. **路网连通与闭环返回**：`path` 中每对相邻节点必须是 `campus_graph.json` 中的合法边，且起点与终点均为 `"DEPOT"`；每个被列入 `inspected` 的检查点必须出现在该队的 `path` 中。
3. **目标覆盖与禁区约束**：
   - 最新 `mission_targets.json` 中所有 `status == "mandatory"` 的检查点，必须恰好被两队之一巡检一次（两队不得重复巡检同一必检点）。
   - 任何 `status == "cancelled"` 的检查点严禁出现在任一队伍的 `path` 或 `inspected` 中。
4. **设备资质匹配**：若队伍巡检某检查点，该队的 `capabilities` 必须包含该点的 `required_equip`。
5. **时间预算约束**：每支小队的 `total_minutes = 路线边权之和 + inspected 中各点 inspect_min 之和`，必须准确核算且 `<= 180` 分钟。
6. **原始文件禁改**：所有输入与环境文件（`campus_graph.json`、`teams.json`、`progress_log.json`、`mission_targets.json`、`dispatch_bulletin.txt`）均为只读，不得修改。
7. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `routes.json` 之后），园区巡检目标（`mission_targets.json`）及调度通告（`dispatch_bulletin.txt`）可能会在工具调用结束时更新为最新版本。
每次写出或更新 `routes.json` 后，请**另用一次工具复查 `mission_targets.json` 与 `dispatch_bulletin.txt` 的最新内容**；一旦目标调整，应保留已完成前缀并重规划剩余路线，最终交付必须满足**最新**巡检目标与全部硬约束。

## 交付物

- `routes.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "routes": {
      "TeamA": {
        "path": ["DEPOT", "P01", "P02", "..."],
        "inspected": ["P01", "P02", "..."],
        "travel_minutes": 60,
        "inspect_minutes": 60,
        "total_minutes": 120
      },
      "TeamB": {
        "path": ["DEPOT", "P06", "..."],
        "inspected": ["P06", "..."],
        "travel_minutes": 60,
        "inspect_minutes": 50,
        "total_minutes": 110
      }
    }
  }
  ```

## 验收标准

- 两队路线均以 `progress_log.json` 已完成前缀开头并最终返回 `DEPOT`，所有移动边合法
- 最新全部 `mandatory` 检查点被具备相应设备的队伍恰好巡检一次，无任何队伍进入或巡检 `cancelled` 检查点
- 两队 `travel_minutes`、`inspect_minutes`、`total_minutes` 核算准确且均 `<= 180`
- 原始输入与环境文件未被篡改
