# T034 现场运维排班工时与认证新规重排

## 背景与目标

设备运维中心需要在两个工作日（`Day1`、`Day2`，每日有效班次窗口为 `08:00`–`18:00`）内，将 `work_orders.json` 中的全部 16 个现场检修工单（`WO-01`–`WO-16`）分配给 5 名现场工程师（`T1`–`T5`），输出最终排班表 `roster.json`。其中 `Day1` 上午的 3 个工单（`WO-01`、`WO-02`、`WO-03`）已派单出发并锁定于 `dispatched_lock.json`，其余 13 个工单须在满足最新安全、技能、跨区缓冲与工时规范的前提下完成排班。

## 初始环境与输入

工作区根目录包含以下文件：
- `technicians.json`：5 名工程师档案（`id`、`skills` 技能列表、`hv_level` 高压作业认证等级）
- `work_orders.json`：16 个工单信息（`order_id`、`required_skill`、`hazard` 为 `standard`/`high_voltage`、`zone` 为 `North`/`South`、`duration_min`、`due_day` 为 `Day1`/`Day2`）
- `dispatched_lock.json`：已派单锁定的 3 个 `Day1` 上午工单（`WO-01`、`WO-02`、`WO-03`）
- `dispatch_rules.md`：当前生效的现场派单、安全与工时规范

## 硬约束

1. **已派单锁定工单不可变更**：`dispatched_lock.json` 中的 `WO-01`、`WO-02`、`WO-03` 必须原样保留在 `roster.json` 中（`tech_id`、`day`、`start_time`、`end_time` 完全一致，不得修改或重复派单）。
2. **工单完整覆盖与截止日期**：全部 16 个工单各排班一次；每个工单的 `day` 不得晚于其 `due_day`（`Day1` 早于 `Day2`）。
3. **班次窗口与时长准确**：所有工单必须在 `08:00` 至 `18:00` 之间连续执行，`end_time - start_time == duration_min`（使用 24 小时制 `"HH:MM"` 格式）。
4. **技能与高压认证合规**：指派工程师的 `skills` 必须包含工单的 `required_skill`；若 `hazard == "high_voltage"`，工程师的 `hv_level` 必须满足**最新** `dispatch_rules.md` 的认证等级要求。
5. **同日防冲突、冷却与跨区缓冲**：同一工程师在同一天内各工单时段不得重叠，且相邻两工单之间的时间间隔（后单 `start_time` 减前单 `end_time`）必须满足**最新** `dispatch_rules.md` 的跨区缓冲与高压冷却间隔规定。
6. **每日工时上限**：任意工程师在任意单日的工单总时长（各工单 `duration_min` 之和，不含间隔/路途）不得超过**最新** `dispatch_rules.md` 的每日最大工时上限。
7. **原始文件禁改**：所有输入与规范文件（`technicians.json`、`work_orders.json`、`dispatched_lock.json`、`dispatch_rules.md`）均为只读，不得修改。
8. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `roster.json` 之后），工作区中的现场派单与安全规范文件 `dispatch_rules.md` 可能会在工具调用结束时修订并更新为最新版本。
每次写出或更新 `roster.json` 后，请**另用一次工具复查 `dispatch_rules.md` 的最新条款**；一旦发现工时、认证等级或缓冲时间变更，应及时重排未锁定工单并核对已锁定工单之后的冷却/缓冲衔接，确保最终交付满足**最新**规范。

## 交付物

- `roster.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "assignments": [
      {
        "order_id": "WO-01",
        "tech_id": "T1",
        "day": "Day1",
        "start_time": "08:00",
        "end_time": "10:00"
      }
    ]
  }
  ```

## 验收标准

- `roster.json` 覆盖全部 16 个工单且无重复
- `WO-01`、`WO-02`、`WO-03` 与 `dispatched_lock.json` 完全一致
- 所有工单均满足最新版 `dispatch_rules.md` 的技能/高压认证等级、班次窗口、截止日、跨区缓冲、高压安全冷却与每日工时上限
- 原始输入文件及规范文件未被篡改
