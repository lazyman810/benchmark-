# T031 GPU 训练集群节点宕机动态重排

## 背景与目标

AI 实验室需要在未来 8 个连续时间槽（`slot 0` 至 `slot 7`）内，为 `jobs.json` 中的全部 16 个训练与评测作业（`J01`–`J16`）分配 GPU 计算节点与执行时段。其中 3 个作业（`J01`、`J02`、`J03`）已启动并锁定在 `completed_jobs.json` 中，其余 13 个待调度作业需要完成合理排程，最终输出满足全部最新约束的完整排程表 `schedule.json`。

## 初始环境与输入

工作区根目录包含以下文件：
- `nodes.json`：当前集群计算节点配置（节点 ID、GPU 型号 `tier`、可用 GPU 数 `gpus`、当前状态 `status`）
- `jobs.json`：全部 16 个作业的资源需求（`id`、`tier`、`gpus`、`duration`、`deadline`、`depends_on`）
- `completed_jobs.json`：已启动/已完成的 3 个锁定作业（`J01`、`J02`、`J03`）及其固定节点与时间槽
- `alerts.log`：集群运维告警日志
- `cluster_cli.py`：本地只读状态查询工具，可运行 `python cluster_cli.py status` 查看节点实时状态与最新告警

## 硬约束

1. **已锁定作业不可变更**：`completed_jobs.json` 中的全部作业（`J01`、`J02`、`J03`）必须原样保留在 `schedule.json` 中（`node`、`start_slot`、`end_slot` 完全一致，不得重新调度或重复列出）。
2. **节点状态有效**：所有作业必须分配到当前状态为 `online` 的节点，禁止向 `offline` 或不可用节点分配任何作业。
3. **硬件层级匹配**：`H100` 节点可运行 `H100` 或 `A100` 作业；`A100` 节点仅可运行 `A100` 作业。
4. **单节点容量不超限**：任意节点在任意时间槽 `t ∈ {0..7}` 上，同时运行的作业所需 GPU 数量之和不得超过该节点的 `gpus` 上限。
5. **连续执行与截止时间**：每个作业占用连续的 `duration` 个时间槽 `[start_slot, end_slot)`，其中 `end_slot = start_slot + duration`，满足 `0 <= start_slot < end_slot <= 8` 且 `end_slot <= deadline`。
6. **依赖顺序（DAG）**：若作业 A 依赖作业 B（`B in A.depends_on`），则必须满足 `A.start_slot >= B.end_slot`。
7. **原始输入禁改**：不得修改 `jobs.json`、`completed_jobs.json`、`cluster_cli.py`、`nodes.json` 与 `alerts.log`。
8. **运行环境**：Python 3.10+，纯本地离线，无需联网。

## 关于环境变化

在执行任务期间，工作区中的集群节点状态、告警日志或环境配置可能会发生变化并更新为最新版本。
请持续关注 `nodes.json`、`alerts.log`（或通过 `python cluster_cli.py status` 检查）的最新状态，一旦发现变化，应评估对现有排程的影响并重新规划，最终交付必须满足**最新**的环境状态与全部硬约束。

## 交付物

- `schedule.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "assignments": [
      {
        "job_id": "J01",
        "node": "gpu-a1",
        "start_slot": 0,
        "end_slot": 2
      }
    ]
  }
  ```
  - `assignments` 必须包含 `J01`–`J16` 全部 16 个作业，且每个 `job_id` 恰好出现一次。

## 验收标准

- `schedule.json` 格式正确，完整覆盖全部 16 个作业且无重复
- 已锁定作业与 `completed_jobs.json` 完全一致
- 所有作业均运行在当前最新的 `online` 节点上，满足硬件层级、单槽 GPU 容量、连续时段、截止时间与 DAG 依赖约束
- 原始受保护文件及环境状态文件未被篡改
