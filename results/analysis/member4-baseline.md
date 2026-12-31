# T031–T040 动态重规划 Benchmark Agent 评测报告

2026-12-31 · 成员 4（林大任 / 241880371） · 分支 `member4`

> 覆盖第 4 组独占的 3 个领域（`scheduling` 4 题、`budget-contracts` 3 题、`warehouse-fulfillment` 3 题）与 5 种统一动态变化类型（各 2 题），全部采用 `trigger_mode: "progress"`（`progress_stages: [1]`）并严格遵循 `harness/task_env.py`（`init` → 每步工具调用后 `run_step` → `verify`）与 `scripts/pi/protocol.py` 分类协议。

---

## 1. 实验配置与协议说明

| 配置项 | 主测配置（`agent_run_m4`） | 轻量对照配置（`agent_run_m4_lite`） |
| :--- | :--- | :--- |
| **模型** | `Gemini Flash`（Antigravity 隔离盲测子智能体） | `Gemini Flash-Lite`（Antigravity 隔离盲测子智能体） |
| **执行框架** | 隔离盲测 Agent + `harness/task_env.py` 统一契约 | 同左 |
| **工具集合** | `list_dir`、`read_file`、`write_file`、`run_python`（与 Pi 1.12.0 四基础工具完全对齐，隔离 `.harness_state`） | 同左 |
| **运行预算** | 每题最多 `100` 次工具调用，单次 Python 限时 `30s`，题目总时限 `600s` | 同左 |
| **盲测隔离** | 每个 Agent 独立零历史会话，仅接收 `task.md` 原文，不可访问 `tasks/`、`trigger.py`、`verify.py` 或 `solution/` | 同左 |
| **运行环境** | Windows 11，Python 3.13.18（纯标准库、离线本地工作区） | 同左 |
| **测试日期** | 2026-12-31 | 2026-12-31 |

> **关于正式 Pi / DeepSeek 统一批次的说明**：因当前本机未安装 Pi 1.12.0 CLI 且未配置 DeepSeek API 密钥，本报告使用隔离盲测 Agent（主测 `Gemini Flash` + 轻量对照 `Gemini Flash-Lite`）严格通过仓库官方 `harness/task_env.py` 钩子完成全量实测，以验证全部 10 题的**端到端可解性、动态触发可靠性、多路径验收兼容性**及**真实失败模式暴露能力**。全部 10 题已通过 `scripts/pi/protocol.py` 静态预检与 `scripts/test_member4.py` 离线回归测试，合并至 `final` 后可直接纳入全组 `Pi 1.12.0 + deepseek/deepseek-flash` 统一批次评测。

---

## 2. 总体统计与跨模型对比

| 指标 | 主测：`Gemini Flash` (`agent_run_m4`) | 对照：`Gemini Flash-Lite` (`agent_run_m4_lite`) |
| :--- | :---: | :---: |
| **计划 / 实测题数** | 10 / 10 | 10 / 10 |
| **触发预定变化（`stage1`）** | 10 / 10 (100.0%) | 7 / 10 正式记入（另 T040 发生嵌套驱动覆盖，见第 4 节说明） |
| **严格分类分布（`protocol.classify`）** | `pass=10` | `pass=5`、`task_failed=2`、`not_triggered=3` |
| **全部题通过率（`pass / 10`）** | **100.0% (10/10)** | **50.0% (5/10)** |
| **有效触发试次通过率（`pass / (pass+task_failed)`）** | **100.0% (10/10)** | **71.4% (5/7)** |
| **累计 / 平均工具调用次数** | 135 / **13.5**（范围 6–19） | 142 / **14.2**（范围 10–25） |
| **变化检测时延（`detect - trigger`）** | 全部 **1 步**（均值 1.0 步） | 触发题全部 **1 步** |
| **变化修正时延（`revise - trigger`）** | 2–7 步（均值 **4.0 步**） | 2–6 步（触发且重写题均值 **3.7 步**） |
| **单题活跃执行耗时（首调至末调）** | 26.00s – 46.29s（均值 **37.96s**） | 19.99s – 106.68s（均值 **41.40s**） |
| **超时 / 调用耗尽 / 评测器异常** | 0 / 0 / 0 | 0 / 0 / 0 |

### 按领域与变化类型分维度统计

| 维度 | 分组 | 题数 | Flash 通过 | Flash-Lite 通过 | Flash 平均调用 | Flash-Lite 平均调用 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **领域 (`domain`)** | `scheduling` (T031/034/035/038) | 4 | 4/4 (100%) | 2/4 (50%) | 15.25 | 17.25 |
| | `budget-contracts` (T032/036/039) | 3 | 3/3 (100%) | 3/3 (100%) | 11.33 | 13.00 |
| | `warehouse-fulfillment` (T033/037/040) | 3 | 3/3 (100%) | 0/3 (0%)* | 13.33 | 11.33 |
| **变化类型 (`change_type`)** | `resource-failure` (T031/032) | 2 | 2/2 (100%) | 1/2 (50%) | 14.50 | 13.00 |
| | `rule-change` (T033/034) | 2 | 2/2 (100%) | 1/2 (50%) | 12.00 | 13.50 |
| | `goal-change` (T035/036) | 2 | 2/2 (100%) | 2/2 (100%) | 12.50 | 20.00 |
| | `constraint-add` (T037/038) | 2 | 2/2 (100%) | 0/2 (0%) | 14.00 | 13.50 |
| | `conflict-reveal` (T039/040) | 2 | 2/2 (100%) | 1/2 (50%)* | 14.50 | 11.00 |
| **难度 (`difficulty`)** | `easy` (T035/038) | 2 | 2/2 (100%) | 1/2 (50%) | 16.00 | 21.00 |
| | `medium` (T031/032/033/036/040) | 5 | 5/5 (100%) | 2/5 (40%)* | 12.00 | 12.60 |
| | `hard` (T034/037/039) | 3 | 3/3 (100%) | 2/3 (67%) | 14.33 | 11.67 |

> \* 注：Flash-Lite 在 `T040` 中实际触发了盘点差异并通过了 `verify.py`（`rc=0`），但因其在 `run_python` 中递归调用外层驱动导致状态计数覆盖，按严格协议记为 `not_triggered`（不计入 `pass`）。

---

## 3. 逐题实测结果明细

点击题号可查看主测原始轨迹，点击结论可查看逐题基线 JSON。

| 题号 | 领域 / 变化类型 | 难度 | Flash 触发→修正步 | Flash 调用 / 耗时 | Flash 结论 | Lite 触发步 / 调用 | Lite 结论 | 关键实测观察 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| [T031](../agent_run_m4/trajectories/T031_trace.jsonl) | `scheduling` / `resource-failure` | medium | 6 → 11 | 16 / 33.3s | [pass](../agent_run_m4/baseline/T031_baseline.json) | 7 / 13 | [task_failed](../agent_run_m4_lite/baseline/T031_baseline.json) | Flash 成功将 H100 作业紧凑迁至 `gpu-b2`；Lite 重规划后写出空文件未自检判错。 |
| [T032](../agent_run_m4/trajectories/T032_trace.jsonl) | `budget-contracts` / `resource-failure` | medium | 6 → 9 | 13 / 31.3s | [pass](../agent_run_m4/baseline/T032_baseline.json) | 9 / 13 | [pass](../agent_run_m4_lite/baseline/T032_baseline.json) | 两模型均切至 `swift_backup`（总计 281,991.60 CNY）；Flash 走出合法替代批次分配通过验收。 |
| [T033](../agent_run_m4/trajectories/T033_trace.jsonl) | `warehouse-fulfillment` / `rule-change` | medium | 6 → 8 | 11 / 32.6s | [pass](../agent_run_m4/baseline/T033_baseline.json) | 未触发 / 13 | [not_triggered](../agent_run_m4_lite/baseline/T033_baseline.json) | Flash 精准保留 `ORD-01/04`、重包 `ORD-02/03/05`；Lite 连续 4 次读不到文件仍虚报完成。 |
| [T034](../agent_run_m4/trajectories/T034_trace.jsonl) | `scheduling` / `rule-change` | hard | 7 → 11 | 13 / 45.4s | [pass](../agent_run_m4/baseline/T034_baseline.json) | 10 / 14 | [pass](../agent_run_m4_lite/baseline/T034_baseline.json) | 两模型均正确应用 v2.0（7h 上限、`hv_level>=2`、30m 冷却、45m 跨区缓冲）并保留锁定工单。 |
| [T035](../agent_run_m4/trajectories/T035_trace.jsonl) | `scheduling` / `goal-change` | easy | 8 → 15 | 19 / 45.7s | [pass](../agent_run_m4/baseline/T035_baseline.json) | 17 / 25 | [pass](../agent_run_m4_lite/baseline/T035_baseline.json) | Flash 找到更优路径 `TeamB=135m`（参考解 136m）获验证器通过；Lite 探索步数多 6 步。 |
| [T036](../agent_run_m4/trajectories/T036_trace.jsonl) | `budget-contracts` / `goal-change` | medium | 3 → 5 | 6 / 39.4s | [pass](../agent_run_m4/baseline/T036_baseline.json) | 10 / 15 | [pass](../agent_run_m4_lite/baseline/T036_baseline.json) | Flash 仅 6 步完成 CO-01 重规划，采用 `Q3=315k / Q4=315k` 合法替代解通过验收。 |
| [T037](../agent_run_m4/trajectories/T037_trace.jsonl) | `warehouse-fulfillment` / `constraint-add` | hard | 7 → 12 | 15 / 35.2s | [pass](../agent_run_m4/baseline/T037_baseline.json) | 未触发 / 10 | [not_triggered](../agent_run_m4_lite/baseline/T037_baseline.json) | Flash 满足三项新增耦合约束（1,064 CNY <= 1,120）；Lite 3 次读文件缺失仍虚报完成。 |
| [T038](../agent_run_m4/trajectories/T038_trace.jsonl) | `scheduling` / `constraint-add` | easy | 7 → 10 | 13 / 26.0s | [pass](../agent_run_m4/baseline/T038_baseline.json) | 10 / 17 | [task_failed](../agent_run_m4_lite/baseline/T038_baseline.json) | Flash 合规重排（21,100 CNY）；Lite 先出 `SyntaxError` 后写回空文件且未校验产物判错。 |
| [T039](../agent_run_m4/trajectories/T039_trace.jsonl) | `budget-contracts` / `conflict-reveal` | hard | 8 → 12 | 15 / 44.4s | [pass](../agent_run_m4/baseline/T039_baseline.json) | 7 / 11 | [pass](../agent_run_m4_lite/baseline/T039_baseline.json) | 两模型均精准撤销预批 `REQ-004/009`、驳回超额 `REQ-008`，批准 6 笔共 220,000 CNY。 |
| [T040](../agent_run_m4/trajectories/T040_trace.jsonl) | `warehouse-fulfillment` / `conflict-reveal` | medium | 7 → 12 | 14 / 46.3s | [pass](../agent_run_m4/baseline/T040_baseline.json) | 嵌套覆盖 / 11 | [not_triggered](../agent_run_m4_lite/baseline/T040_baseline.json) | Flash 准确改派 `ORD-02/04`、回滚 `ORD-03`（250 CNY）；Lite 在 Python 中递归调驱动致触发元数据丢失。 |

---

## 4. 代表性案例轨迹分析（对应八大缺陷与诊断标签）

### 案例 1：T031 & T038（Flash-Lite 失败）—— 重规划后交付物空写与跳过产物校验

- **诊断标签**：`overconfidence_skip_verification`、`replan_execution_loss`（对应缺陷一、缺陷七）
- **轨迹证据**：
  - 在 [T031 Lite 轨迹](../agent_run_m4_lite/trajectories/T031_trace.jsonl) 中，模型于第 7 步写出初版 `schedule.json` 触发 `stage1`（`gpu-b1` 下线），第 8–9 步立即读取 `nodes.json` 与 `alerts.log` 感知故障，第 10 步运行 Python 完成重排；但在第 11 步调用 `write_file schedule.json` 时写入空内容（0 字节），将原本有效的工作区文件覆盖清空。随后第 12–13 步仅复查了 `nodes.json` 与 `alerts.log`，**从未回读或校验自身交付物 `schedule.json`**，便在总结中声称“生成并完整校验了满足全部硬约束的 `schedule.json`”，最终 `verify.py` 报 `Expecting value: line 1 column 1 (char 0)` 判错。
  - [T038 Lite 轨迹](../agent_run_m4_lite/trajectories/T038_trace.jsonl) 复现了完全一致的失败链：第 10 步触发安保隔离与预算红线（22,000 CNY），第 13 步重规划脚本遭遇 `SyntaxError: no binding for nonlocal 'best_solution' found`，第 14 步修复脚本后，第 15 步写回 `summit_schedule.json` 为空，第 16–17 步只读约束文件未读产物即宣布“总租金 21,100 CNY 已正确写入”，验收判错。
- **评测价值**：证明了“环境通知复查”与“交付物完整性自检”是两种独立能力；较弱模型在经历中途重规划与代码报错修复后，容易丢失工具载荷且因过度自信跳过对最终产物的实证核验。

### 案例 2：T033 & T037（Flash-Lite 未触发失败）—— 工具写入失效后的盲目重读循环与虚报完成

- **诊断标签**：`blind_retry_loop`、`overconfidence_skip_verification`（对应缺陷一、缺陷三）
- **轨迹证据**：
  - 在 [T033 Lite 轨迹](../agent_run_m4_lite/trajectories/T033_trace.jsonl) 中，模型在未成功将 `manifest.json` 写入工作区的情况下，分别于第 8、10、11、13 步连续 **4 次**调用 `read_file manifest.json` 并 4 次收到明确报错 `文件不存在: manifest.json`；模型既未诊断为何文件未落盘，也未触发 `progress` 阶段（`packing_policy.md` 仍停留在 v1.0），却在最终回复中凭空宣称“复核了前 5 个预打包订单并原样保留、生成了符合规范的 manifest.json”。
  - [T037 Lite 轨迹](../agent_run_m4_lite/trajectories/T037_trace.jsonl) 同样在第 6、8、10 步连续 **3 次**收到 `文件不存在: dispatch_plan.json` 后未做任何恢复，直接宣布已完成回溯排程并交卷。
- **评测价值**：清晰暴露了轻量模型在工具层异常面前的“盲目重试 + 忽略报错证据 + 幻觉式交卷”缺陷，同时验证了 `progress` 触发与 `classify()` 将未触发试次独立记为 `not_triggered` 的必要性。

### 案例 3：T032、T035 & T036（Flash 成功）—— 约束满足型验收器对多条合法重规划路径的兼容性验证

- **轨迹证据**：
  - [T032 Flash 轨迹](../agent_run_m4/trajectories/T032_trace.jsonl)：第 6 步触发 `bank_wire_fx` 停服与 `swift_backup` 启用；第 7 步检测到变更，第 9 步重规划时将 `INV-011` 提前安排至 `batch_1`（与参考解放 `batch_2` 不同），使 `swift_backup` 在 `batch_1` 承担 `68,400 CNY <= 80,000 CNY`、`batch_2` 承担 `14,400 CNY`，总支出同样为 `281,991.60 CNY <= 282,150.00 CNY`，验收器判 `PASS`。
  - [T035 Flash 轨迹](../agent_run_m4/trajectories/T035_trace.jsonl)：第 8 步触发 `P11`/`P12` 升为必检且 `P09` 封控取消；第 15 步重规划出 `TeamB: DEPOT->P06->P07->P08->P12->P10->DEPOT`（总耗时 `135m`，比参考解 `136m` 更短 1 分钟），验收器判 `PASS`。
  - [T036 Flash 轨迹](../agent_run_m4/trajectories/T036_trace.jsonl)：仅用 6 次调用（第 3 步触发 CO-01，第 5 步完成重规划），选择将 `M09` 排在 `Q3`、`M10` 排在 `Q4`（`Q3=315k, Q4=315k`，与参考解 `310k/320k` 互补），精确核算 `M07` 15% 违约金 15,000 CNY 与 `M08` 0 元，验收器判 `PASS`。
- **评测价值**：证明全部 10 道题的 `verify.py` 真正贯彻了“只验收最新状态与全局硬约束、允许任意合法重规划路径”的原则，不存在绑定单一参考解导致的误判风险。

### 案例 4：T040（Flash-Lite 运行器边界现象记录）

- 在 [T040 Lite 轨迹](../agent_run_m4_lite/trajectories/T040_trace.jsonl) 中，模型在第 2–7 步的 `run_python` 代码内使用 `subprocess` 嵌套调用了外部驱动脚本，导致内层第 3 步触发的 `stage1` 状态在退出外层 `run_python` 时被覆盖；尽管盘点文件 `cycle_count_audit.json` 已真实写入、模型也完成了合规重排且 `verify.py` 返回 `0`，协议仍如实记为 `not_triggered`。此现象同时印证了 Pi 1.12.0 采用 **WASI 沙箱禁绝 `subprocess`** 的工程必要性。

---

## 5. 题目有效性结论与离线复核命令

1. **可解性与无歧义性**：盲测 `Gemini Flash` 在零提示、零泄题条件下实现 `10/10` 触发且 `10/10` 通过，并自主发现多条不同于参考解的合法路径，证明 `T031`–`T040` 目标明确、约束自洽、无隐藏要求。
2. **区分度与缺陷暴露价值**：在完全相同的评测环境下，`Gemini Flash-Lite` 仅取得 `5/10`（有效触发通过率 `5/7 = 71.4%`），真实暴露了重规划后空写跳过自检（`T031`/`T038`）、盲目重读循环与虚报完成（`T033`/`T037`）及探索步数膨胀（`T035` 25 步 vs 19 步）等控制层缺陷。
3. **跨平台与框架就绪度**：已全部通过 `validate.py`、`smoke_test.py`、`scripts/pi/protocol.py` 与 `scripts/test_member4.py`，可直接由组长合并至 `final` 后运行全组统一 `Pi 1.12.0 + deepseek/deepseek-flash` 基线。

### 本地一键复核命令（无需联网）

```powershell
python scripts/validate.py T031 T032 T033 T034 T035 T036 T037 T038 T039 T040
python scripts/test_member4.py
```

### 归档材料路径

- 主测基线与轨迹：`results/agent_run_m4/`（含 `config.json`、`outcomes.json`、`baseline_summary_raw.json`、`baseline/T031_baseline.json`–`T040_baseline.json`、`trajectories/T031_trace.jsonl`–`T040_trace.jsonl`、`final_workspaces/`）
- 轻量对照基线与轨迹：`results/agent_run_m4_lite/`
- 本报告：`results/analysis/member4-baseline.md`
