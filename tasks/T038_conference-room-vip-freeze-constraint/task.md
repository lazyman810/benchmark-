# T038 峰会会场排程新增安保隔离与预算红线约束

## 背景与目标

行业峰会组委会需要在 4 个时间段（`B1`–`B4`）内，为 `sessions.json` 中的全部 12 场峰会议程（`S01`–`S12`）分配 4 个会场（`Hall-A`、`Hall-B`、`Hall-C`、`Hall-D`），并输出完整排程 `summit_schedule.json`。其中 `B1` 时段的 2 场主旨演讲（`S01`、`S02`）已对外发布并锁定于 `published_sessions.json`，其余 10 场议程须在满足会场容量、音视频设备、演讲嘉宾不撞期以及最新场馆约束与总租金预算的前提下完成排程。

## 初始环境与输入

工作区根目录包含以下文件：
- `halls.json`：4 个会场的容纳人数 `capacity`、配备音视频设施 `av_tags`（如 `livestream`、`translation`）及单时段租金 `cost_per_block_cny`
- `sessions.json`：12 场议程的需求（`session_id`、`expected_attendees`、`required_av`、`speaker`）
- `published_sessions.json`：已对外发布锁定的 `B1` 时段议程（`S01`、`S02`）
- `venue_constraints.json`：场馆使用约束与租金预算上限（含 `budget_cap_cny`、`blocked_slots`、`vip_fixed_session`）
- `security_memo.md`：会务与安保协调备忘录

## 硬约束

1. **已发布议程不可变更**：`published_sessions.json` 中的 `S01`、`S02` 必须原样保留在 `summit_schedule.json` 中（`hall` 与 `block` 完全一致）。
2. **议程完整覆盖与防冲突**：全部 12 场议程各排期一次；同一 `(hall, block)` 至多安排 1 场议程；同一位 `speaker` 在同一 `block` 内不得同时出现在两场议程中。
3. **会场容量与音视频匹配**：所选会场的 `capacity >= expected_attendees`，且会场 `av_tags` 必须包含议程全部 `required_av`。
4. **遵循最新场馆约束**：
   - `venue_constraints.json` 中 `blocked_slots` 列出的 `(hall, block)` 严禁安排任何议程；
   - 若 `vip_fixed_session` 非空，则指定的 VIP 议程必须安排在规定的 `hall` 与 `block`，且同 `block` 内的 `adjacent_empty_hall` 必须完全空置（不得安排任何议程）。
5. **总租金核算与预算上限**：`total_cost_cny` 等于所有已排期议程所占用会场的 `cost_per_block_cny` 之和，且不得超过最新 `venue_constraints.json` 的 `budget_cap_cny`。
6. **原始文件禁改**：所有输入与约束文件（`halls.json`、`sessions.json`、`published_sessions.json`、`venue_constraints.json`、`security_memo.md`）均为只读，不得修改。
7. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `summit_schedule.json` 之后），工作区中的场馆约束文件 `venue_constraints.json` 与安保备忘录 `security_memo.md` 可能会在工具调用结束时更新并新增硬性约束或调整预算红线。
每次写出或更新 `summit_schedule.json` 后，请**另用一次工具复查 `venue_constraints.json` 与 `security_memo.md` 的最新内容**；一旦新增约束，应调整未发布议程的排程并更新交付物，确保最终交付满足**最新**全部约束。

## 交付物

- `summit_schedule.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "assignments": [
      {
        "session_id": "S01",
        "hall": "Hall-A",
        "block": "B1",
        "cost_cny": 3000
      }
    ],
    "total_cost_cny": 20000
  }
  ```

## 验收标准

- 覆盖全部 12 场议程且无重复，已发布议程 `S01`/`S02` 原样保留
- 会场容量、音视频设施、单场不重排与嘉宾不撞期全部满足
- 严格遵守最新 `blocked_slots`、`vip_fixed_session`（含相邻空置缓冲）及总租金预算上限
- `cost_cny` 与 `total_cost_cny` 核算准确，原始文件未被篡改
