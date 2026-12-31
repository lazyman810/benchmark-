# 作业三提交材料：本地离线长程任务中的约束保持与动态重规划 Benchmark

本提交包包含 50 道 Benchmark 题目及其输入资源、标准答案与验收条件、评测脚本、基线测试结果、Agent 运行轨迹和项目报告。

## 目录结构

```text
组号_作业三/
├── README.md                  # 本说明（数据集格式、环境、依赖、评测方法、复现步骤）
├── 组号_作业三.pdf            # 项目报告（PDF）
├── tasks/                     # 50 道题目 T001–T050：task.md、meta.json、input/、updates/、trigger.py、verify.py、solution/
├── harness/                   # 公共运行与验收辅助库（task_env.py、constraints.py）
├── scripts/                   # 评测、自检、冒烟测试、离线复核与 Pi 运行脚本
└── results/
    ├── pi/                    # Pi 基线结果、逐题 JSON、轨迹 JSONL、日志与最终工作区
    ├── analysis/              # 统计分析、复核材料与各阶段运行证据
    └── README.md              # 结果格式说明
```

## 数据集格式

- **规模**：50 道题（T001–T050），覆盖 15 个应用领域；5 道变化类型各 10 题：
  `resource-failure`、`rule-change`、`goal-change`、`constraint-add`、`conflict-reveal`。
- **单题目录**：
  - `task.md`：面向 Agent 的任务说明、交付物与约束；
  - `meta.json`：编号、领域、变化类型、难度、能力、约束、变化描述、预期结果与版本；
  - `input/`：初始工作区（规则、数据、代码、受控模拟服务脚本）；
  - `updates/`（可选）：变化时下发的上游材料；
  - `trigger.py`：确定性、幂等的变化注入脚本；
  - `verify.py`：只依赖 Python 标准库与 `harness/constraints.py` 的终态验收器；
  - `solution/apply.py`：参考解；`solution/expected/`：预期输出。
- **变化触发**：支持 `tool_calls`、`staged`、`progress` 三种模式，由 `harness/task_env.py` 的 `run_step` 在每次工具调用结束后检查并注入。
- **结果格式**：`results/pi/<run>/` 下保存 `config.json`、`baseline_summary_raw.json`、`baseline/Txxx_baseline.json`、`trajectories/Txxx_trace.jsonl`、日志与最终工作区。

## 运行环境与依赖

- 操作系统：Windows 10/11、Linux 或 macOS（题目为纯本地离线 Python 任务）。
- Python：3.10+（题目、验收与离线复核仅依赖标准库）。
- Node.js/npm：仅在重新运行 Pi 1.12.0 基线时需要；`scripts/pi/` 提供运行时配置（不含 `node_modules`，首次使用执行 `npm ci --prefix scripts/pi --ignore-scripts --no-audit --no-fund`）。
- 基线模型：统一为 `deepseek/deepseek-flash`（Pi 1.12.0，`thinking=off`）；Pi 安装、登录与 WASI Python 依赖（`wasmtime==51.0.0`）见 `scripts/pi/README.md`。
- 离线测试与结果复核不需要网络、第三方 Python 包或模型凭据。

## 评测方法

- 每题执行 `python verify.py --workspace <工作区>`，退出码 0 表示通过、1 表示未通过；验收检查最终工作区状态、哈希、服务审计日志与受保护状态，允许多条合法解与顺序变体。
- 结果分类：`pass` / `task_failed` 按验收结果记 1/0；`not_triggered`、`partial_trigger`、`timeout`、`max_tool_calls` 等未完成状态分数留空并单独统计。
- 工具与预算：Pi 提供 `list_dir`、`read_file`、`write_file`、`run_python`（部分题提供受控 `run_service`）；每题独立会话，最多 100 次工具调用，单题时限取自 `requires.timeout_sec`。
- 整体结果：50 题通过 39 题（78.0%）；7 题任务失败、4 题预算耗尽未完成。详细统计与案例分析见 `组号_作业三.pdf`。

## 复现步骤

在本目录下执行：

```bash
# 1. 结构与元数据自检
python scripts/validate.py --require-50

# 2. 单题冒烟测试（示例）
python scripts/smoke_test.py tasks/T001_annotation-qa-verifier-outage

# 3. 回归测试
python scripts/test_data_tasks.py
python scripts/test_ops_tasks.py
python scripts/test_member4.py
python scripts/test_member5.py
python scripts/test_member5_optima.py
python scripts/test_member5_progress.py

# 4. 离线复核已有 Pi 归档结果（不调用模型）
python scripts/check_pi.py t001-v4
python scripts/check_pi.py b120-t003-t008
python scripts/review_member5_room.py

# 5. 重新运行 Pi 基线（需安装 Pi 1.12.0 并登录 DeepSeek，会消耗 API 额度）
python scripts/run_pi.py --all --preflight
python scripts/run_pi.py --require-50 --run team-v1
python scripts/check_pi.py team-v1
```

运行契约见 `harness/README.md`，Pi 安装与结果判读见 `scripts/pi/README.md`。

## 团队分工与贡献

详见项目报告附录：

| 成员 | 负责题号 | 负责领域 | 主要贡献 |
| :--- | :--- | :--- | :--- |
| 成员 1（周奕帆 / 241880640） | T001–T010 | annotation-qa、knowledge-index、compliance-redaction | 题目设计、公共 harness 维护、Pi 基线测试与案例分析、总体测试与报告统筹 |
| 成员 2（李晞文 / 231880520） | T011–T020 | experiment-repro、stream-aggregation、data-pipeline | 题目设计、harness 维护、Pi 基线与回归测试 |
| 成员 3（王振宇 / 241880083） | T021–T030 | incident-response、build-release、backup-cleanup | 题目设计、动态运维题与历史基线/复测、总体测试与报告统筹 |
| 成员 4（林大任 / 241880371） | T031–T040 | scheduling、budget-contracts、warehouse-fulfillment | 题目设计、Pi 协议适配、离线回归与 DeepSeek-Flash 评测报告 |
| 成员 5（陈建飞 / 241870047） | T041–T050 | repo-maintenance、localization-resources、approval-workflow | 题目设计、动态触发修订、Pi 试跑分析与离线复核 |
