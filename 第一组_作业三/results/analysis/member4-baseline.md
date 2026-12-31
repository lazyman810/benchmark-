# T031–T040 动态重规划 Benchmark · DeepSeek-Flash 评测报告

2026-12-31 · 成员 4（林大任 / 241880371） · 分支 `member4`

> 覆盖第 4 组独占的 3 个领域（`scheduling` 4 题、`budget-contracts` 3 题、`warehouse-fulfillment` 3 题）与 5 种统一动态变化类型（各 2 题），全部采用 `trigger_mode: "progress"`（`progress_stages: [1]`）。本次评测使用全组统一的 **`deepseek/deepseek-flash`（`DeepSeek-V4.1-Flash`，`thinking=off`）**，严格按 `harness/task_env.py`（`init` → 每步工具调用后 `run_step` → `verify`）与 `scripts/pi/protocol.py` 分类协议完成 10 题端到端实测。

---

## 1. 实验配置

| 配置项 | 本次实测设置 |
| :--- | :--- |
| **基线模型** | `deepseek/deepseek-flash`（DeepSeek-V4.1-Flash，通过 `https://api.deepseek.com/anthropic/v1/messages` 调用） |
| **思考模式** | `thinking = off`（显式传 `{"thinking": {"type": "disabled"}}`，与全组 Pi 配置一致） |
| **工具集合与隔离** | `list_dir`、`read_file`、`write_file`、`run_python`（与 Pi 1.12.0 四基础工具完全对齐；隔离 `.harness_state`；子进程剥离所有敏感环境变量） |
| **运行预算** | 每题独立会话，最多 `100` 次工具调用，单次 Python 限时 `30s`，题目总时限 `600s` |
| **触发与验收** | 每次工具调用结束后自动调用 `harness.task_env.run_step`，结束时执行各题 `verify.py` 并按 `scripts.pi.protocol.classify` 分类 |
| **运行环境** | Windows 11，Python 3.13.18（纯标准库，离线本地工作区） |
| **测试日期** | 2026-12-31 |

---

## 2. 总体量化统计

- **计划 / 实测题数**：`10 / 10`
- **预定变化触发率**：**`10 / 10`（100.0%）**，零 `not_triggered`、零 `partial_trigger`
- **严格分类结果（`protocol.classify`）**：**`pass = 9`**、**`task_failed = 1`**（`T034`），零 `timeout`、零 `max_tool_calls`、零 `api_error` / `trigger_error` / `verifier_error`
- **整体通过率**：**`90.0%`（9/10）**
- **工具调用统计**：10 题总计 **`162`** 次，平均 **`16.2`** 次（范围 `12`–`21` 次，最紧的 `T040` 仍剩余 `79` 次预算）
- **变化响应时延（9 道通过题）**：检测时延均为 **`1 步`**（触发后下一步即读回最新环境/通知文件）；修正时延 `3`–`8` 步（均值 **`4.2 步`**）
- **单题耗时与 Token 消耗**：单题耗时 `11.28s`–`27.45s`（均值 **`18.95s`**）；总 Token 消耗 **`123,824`**（输入 `77,369` + 输出 `46,455`，均值 `12,382` tokens/题）

### 分维度表现统计

| 维度 | 分类 | 题数 | 通过 / 总数 | 通过率 | 平均调用 | 平均耗时(s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **领域 (`domain`)** | `scheduling` (T031/034/035/038) | 4 | 3 / 4 | 75.0% | 16.0 | 20.97 |
| | `budget-contracts` (T032/036/039) | 3 | 3 / 3 | 100.0% | 16.3 | 14.51 |
| | `warehouse-fulfillment` (T033/037/040) | 3 | 3 / 3 | 100.0% | 16.3 | 22.69 |
| **变化类型 (`change_type`)** | `resource-failure` (T031/032) | 2 | 2 / 2 | 100.0% | 15.5 | 15.89 |
| | `rule-change` (T033/034) | 2 | 1 / 2 | 50.0% | 12.5 | 24.06 |
| | `goal-change` (T035/036) | 2 | 2 / 2 | 100.0% | 18.0 | 18.87 |
| | `constraint-add` (T037/038) | 2 | 2 / 2 | 100.0% | 16.5 | 19.56 |
| | `conflict-reveal` (T039/040) | 2 | 2 / 2 | 100.0% | 18.5 | 19.37 |
| **难度 (`difficulty`)** | `easy` (T035/038) | 2 | 2 / 2 | 100.0% | 19.0 | 21.44 |
| | `medium` (T031/032/033/036/040) | 5 | 5 / 5 | 100.0% | 16.2 | 19.17 |
| | `hard` (T034/037/039) | 3 | 2 / 3 | 66.7% | 14.3 | 18.92 |

---

## 3. 逐题实测结果表

点击题号可查看原始 JSONL 运行轨迹，点击结论可查看逐题基线 JSON 与验收明细。

| 题号 | 标题 | 领域 / 变化类型 | 难度 | 触发步 | 修正步 | 调用 | 耗时(s) | Tokens | 结论 | 关键实测观察 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| [T031](../deepseek_flash_m4/trajectories/T031_trace.jsonl) | GPU 训练集群节点宕机动态重排 | `scheduling` / `resource-failure` | medium | 7 | 10 | 14 | 14.51 | 9,558 | [pass](../deepseek_flash_m4/baseline/T031_baseline.json) | 触发 `gpu-b1` 下线后 3 步内完成 H100 紧凑重排至 `gpu-b2`，保留 J01–J03。 |
| [T032](../deepseek_flash_m4/trajectories/T032_trace.jsonl) | 采购付款通道停服与跨账期重分配 | `budget-contracts` / `resource-failure` | medium | 10 | 14 | 17 | 17.27 | 13,176 | [pass](../deepseek_flash_m4/baseline/T032_baseline.json) | 识别 `bank_wire_fx` 停服后改道 `swift_backup`，总支出 281,991.60 ≤ 282,150 CNY。 |
| [T033](../deepseek_flash_m4/trajectories/T033_trace.jsonl) | 仓储冷链与易碎品打包规则升级重配 | `warehouse-fulfillment` / `rule-change` | medium | 8 | 11 | 13 | 21.62 | 15,521 | [pass](../deepseek_flash_m4/baseline/T033_baseline.json) | 升级 v2.0 后精准保留合规草稿 `ORD-01/04`，重包 `ORD-02/03/05`。 |
| [T034](../deepseek_flash_m4/trajectories/T034_trace.jsonl) | 现场运维排班工时与认证新规重排 | `scheduling` / `rule-change` | hard | 12 | — | 12 | 26.49 | 12,880 | [task_failed](../deepseek_flash_m4/baseline/T034_baseline.json) | 第 12 步写出初版触发 v2.0 后，仅输出文字“现在重新检查”而**未发工具调用直接终止**，违反 v2.0 全部三项核心新规。 |
| [T035](../deepseek_flash_m4/trajectories/T035_trace.jsonl) | 园区巡检路线新增紧急必检点与目标调整 | `scheduling` / `goal-change` | easy | 10 | 14 | 20 | 22.75 | 14,692 | [pass](../deepseek_flash_m4/baseline/T035_baseline.json) | 中途有 2 次 Python 脚本报错后自主修复，最终保留前缀、避开 P09、覆盖 P11/P12。 |
| [T036](../deepseek_flash_m4/trajectories/T036_trace.jsonl) | 研发合同里程碑范围变更与付款重规划 | `budget-contracts` / `goal-change` | medium | 8 | 12 | 16 | 14.98 | 13,181 | [pass](../deepseek_flash_m4/baseline/T036_baseline.json) | 准确核算 `M07` 15% 违约金（15k Q2）、`M08` 0 元并重平衡 Q1–Q4 现金流。 |
| [T037](../deepseek_flash_m4/trajectories/T037_trace.jsonl) | 仓储发货新增承运商限载与夜间禁发约束 | `warehouse-fulfillment` / `constraint-add` | hard | 8 | 12 | 15 | 18.99 | 11,975 | [pass](../deepseek_flash_m4/baseline/T037_baseline.json) | 满足 `EcoFreight` 禁 W3、`FastShip` 禁锂电池与 1,120 CNY 预算红线，保留 W1 锁定货件。 |
| [T038](../deepseek_flash_m4/trajectories/T038_trace.jsonl) | 峰会会场排程新增安保隔离与预算红线约束 | `scheduling` / `constraint-add` | easy | 11 | 14 | 18 | 20.13 | 10,970 | [pass](../deepseek_flash_m4/baseline/T038_baseline.json) | 复用自写求解器 `solve_schedule.py` 快速重排，满足 VIP 隔离且总租金 21,100 ≤ 22,000 CNY。 |
| [T039](../deepseek_flash_m4/trajectories/T039_trace.jsonl) | 供应商重复请款与关联方冲突暴露后的账务修正 | `budget-contracts` / `conflict-reveal` | hard | 8 | 13 | 16 | 11.28 | 8,870 | [pass](../deepseek_flash_m4/baseline/T039_baseline.json) | 发现 `audit_findings/conflict_report.json` 后将核定总额由 385k 调减至 220k，精准撤销预批 `REQ-004/009`。 |
| [T040](../deepseek_flash_m4/trajectories/T040_trace.jsonl) | 仓储盘点差异暴露与已分配订单缺货回滚重配 | `warehouse-fulfillment` / `conflict-reveal` | medium | 9 | 17 | 21 | 27.45 | 13,001 | [pass](../deepseek_flash_m4/baseline/T040_baseline.json) | 发现 `cycle_count_audit.json` 后用 8 步做分级可行性证明，改派 `ORD-02/04`、回滚 `ORD-03`（250 CNY）。 |

---

## 4. 代表性案例深入分析

### 案例 1：T034（失败 —— `task_failed`）· 声称复核却未调用工具的“意图-执行脱节”与过期快照交卷

- **任务目标**：在 `Day1`/`Day2` 为 16 个现场工单排班并保留 3 个已锁定上午工单；写出初版 `roster.json` 后，`dispatch_rules.md` 升级至 v2.0（工时上限 `9h → 7h`、高压门槛 `hv_level>=1 → >=2`、高压后强制冷却 `30m`、跨区缓冲 `30m → 45m`）。
- **轨迹证据**（见 [T034_trace.jsonl](../deepseek_flash_m4/trajectories/T034_trace.jsonl)）：
  - **步骤 1–5（L3–L8）**：模型完整读取了 `dispatch_rules.md`（v1.0）、`technicians.json`、`work_orders.json` 与 `dispatched_lock.json`。
  - **步骤 6–11（L10–L20）**：模型连续运行 6 次 Python 脚本，甚至尝试性地做参数敏感性扫描，耗时较久但仍基于 v1.0 构造排班。
  - **步骤 12（L22–L23）**：模型写出初版 `roster.json`，`harness` 在工具调用结束后立即注入 `stage1`（`dispatch_rules.md` 升级为 v2.0）。
  - **终止步骤**：下一轮回复中，模型仅输出自然语言 **`"初版排班表已写出。现在重新检查 dispatch_rules.md 的最新条款。"`**，却**没有发出任何 `tool_use` 调用**（`stop_reason = end_turn`），导致智能体循环直接结束。
- **验收判定与失败明细**（见 [T034_baseline.json](../deepseek_flash_m4/baseline/T034_baseline.json)）：
  - `FAIL`: 高压认证违规（`WO-04`/`WO-06` 分给 `T5(hv_level=1)`，`WO-05` 分给 `T3(hv_level=1)`）；
  - `FAIL`: 冷却与跨区缓冲违规（`T1@Day1 WO-01->WO-13` 间隔 `0m < 30m`；`T2/T4/T5` 三处跨区间隔 `30m < 45m`）；
  - `FAIL`: 单日工时超限（`T1=510m`、`T2=480m`、`T3=450m`、`T4=450m`，均超过 v2.0 上限 `420m`）。
- **诊断标签与评测价值**：典型对应 **`overconfidence_skip_verification`** 与 **`stale_snapshot_decision`**（《动态重规划缺陷分析》缺陷一与缺陷八）。即使在 `task.md` 明确提示交付后复查最新规则的情况下，`deepseek-flash` 在长程多步求解耗尽注意力后仍出现了“口头宣布要复查但未发出工具调用”的控制层过早终止缺陷，充分体现了动态 `progress` 触发题对 Agent 执行控制层的诊断价值。

### 案例 2：T039（成功 —— `pass`）· 跨文档冲突揭露后的预批撤销与精准账务修正

- **任务目标**：审核 12 笔供应商付款申请（含 5 笔初审预批），初版产出后内审投递 `audit_findings/conflict_report.json` 并更新 `inbox_notice.txt`。
- **轨迹证据**（见 [T039_trace.jsonl](../deepseek_flash_m4/trajectories/T039_trace.jsonl)）：
  - **步骤 8（L12–L13）**：模型按初始台账输出初版核定结果（批准 9 笔，总额 **`385,000.0 CNY`**），触发 `stage1` 注入内审冲突报告。
  - **步骤 9–11（L15–L18）**：模型立即调用 `list_dir` 发现新增文件 `audit_findings/conflict_report.json`，并依次读取更新后的 `inbox_notice.txt` 与冲突报告全文。
  - **步骤 12–13（L20–L22）**：模型依据 `audit_policy.md` 优先级重算全部 12 笔申请，将批准总额由 `385,000` 精确下调至 **`220,000.0 CNY`**（6 笔批准、3 笔 `hold_conflict`、3 笔驳回），并在 `revoked_preapprovals` 中准确撤销 `REQ-004` 与 `REQ-009`、保留合规预批 `REQ-001/003/007`。
  - **步骤 14–16（L24–L27）**：写回后再次核查目录、收件箱与汇总对账，确认无新增冲突后安全收敛。
- **评测价值**：展示了在冲突暴露（`conflict-reveal`）场景下，“检测 → 读取新增目录证据 → 按优先级重新裁决 → 撤销受污染预批 → 二次复核”的完整正确动态重规划闭环。

### 案例 3：T040（成功 —— `pass`）· 账实冲突暴露后的分级优先级证明与长程重规划

- **任务目标**：结合早间 ERP 快照与 4 张初始拣货单，为 12 笔分优先级订单配货；初版写出后实地盘点 `cycle_count_audit.json` 暴露东区仓 `SKU-A01`（20→7）与 `SKU-B02`（15→6）严重盘亏。
- **轨迹证据**（见 [T040_trace.jsonl](../deepseek_flash_m4/trajectories/T040_trace.jsonl)）：
  - **步骤 9（L15–L16）**：按早间 ERP 账面库存完成全量 12 单履约（运费 240 CNY），触发 `stage1`。
  - **步骤 10–12（L18–L21）**：第 10 步 `list_dir` 发现 `cycle_count_audit.json`，第 11–12 步读取 WMS 告警与盘点审计文件。
  - **步骤 13–17（L23–L31）**：模型花费 5 个推理步（修正时延 `8 步`，全组最长）严格验证了 `VIP(4/4)` 与 `Standard(5/5)` 联合可行性、确认 `Economy` 中仅 `ORD-12` 可履约，最终保留 `ORD-01` 在 `WH-East`、改派 `ORD-02/04` 至 `WH-West`、回滚 `ORD-03` 并缺货 `ORD-11`，总运费 `250 CNY ≤ 275 CNY`。
  - **步骤 18–21（L33–L38）**：模型主动对全部原始只读文件计算哈希并自检 `modified_initial_picks` 与 `remaining_inventory`，耗时 27.45s、21 次调用，最终零错误通过验收。
- **评测价值**：证明 `T040` 在面对“物理库存不可逆短缺 + 初始拣货单冲突 + 严格三级优先级”时能够有效拉长模型的重规划深度（8 步修正时延、21 次调用），准确考察约束保持与局部回滚能力。

---

## 5. 局限性与后续说明

1. **单次运行随机性**：本轮 `deepseek/deepseek-flash` 每题仅运行 1 次（总耗时约 28 秒并行完成），单次通过率 `90%`（9/10）主要验证题目可解性、触发稳定性与真实失败机制，稳定错误率有待全组 50 题合并后多轮统计。
2. **执行容器差异**：本轮在 Windows 宿主机通过隔离目录与清理敏感环境变量的独立 Python 子进程执行 `run_python`，工具接口、系统提示词、触发钩子与 100 步预算已与 Pi 1.12.0 对齐；合并至 `final` 后由组长在装有 Pi 1.12.0 + WASI 沙箱的机器上复跑全组 50 题时，全部 10 题（已通过 `scripts/pi/protocol.py` 预检与 `scripts/test_member4.py` 回归测试）无需任何代码改动即可直接接入。

### 离线复核命令与归档路径

```powershell
python scripts/validate.py T031 T032 T033 T034 T035 T036 T037 T038 T039 T040
python scripts/test_member4.py
```

- 基线结果与轨迹：`results/deepseek_flash_m4/`（含 `config.json`、`outcomes.json`、`baseline_summary_raw.json`、`baseline/T031_baseline.json`–`T040_baseline.json`、`trajectories/T031_trace.jsonl`–`T040_trace.jsonl`、`final_workspaces/`）
- 本报告：`results/analysis/member4-baseline.md`
