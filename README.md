# 智能规划小组作业 —— Agent Benchmark（50 题）

课程作业三：组队构建高价值 Benchmark。本仓库用于统一管理 50 道题目的资源、评测脚本、基线测试记录、运行轨迹和项目报告。

> 作业原始要求见 [作业要求.md](作业要求.md)。

## 选题方向（已定稿）

**唯一大方向**：本地离线环境中的长程任务——**约束保持与动态重规划**。

在执行过程中，环境/规则会发生变化（资源失效、规则变更、目标调整、约束新增、冲突暴露），要求 Agent 感知变化、调整计划，并使最终状态满足最新约束。15 个领域、五人分工、覆盖矩阵与设计依据见 **[docs/选题方向与领域清单.md](docs/选题方向与领域清单.md)**。

## 目录结构

```text
.
├── 作业要求.md                  # 原始作业要求
├── README.md                    # 本文件
├── docs/
│   ├── 选题方向与领域清单.md     # ★ 方向定稿：15 领域、五人分工、5×5 覆盖矩阵
│   ├── 题目编写指南.md          # 单题规范、meta.json 字段、trigger/verify 契约、质量清单
│   └── report/项目报告模板.md    # 学术论文结构的报告模板
├── harness/                     # ★ 公共运行与验收辅助库
│   ├── README.md                # init / trigger / verify 运行时契约
│   ├── task_env.py              # 工作区初始化、变化触发、验收统一入口
│   └── constraints.py           # verify.py 通用断言工具（Checker 等）
├── scripts/
│   ├── validate.py              # 结构、元数据、领域/变化矩阵自检
│   └── smoke_test.py            # 单题冒烟测试（初始失败 → 触发 → 幂等 → 参考解通过）
├── tasks/
│   ├── _template/               # 单题模板（含 trigger.py）
│   ├── _example/                # 完整示范题（不计入 50 题）
│   ├── schema/task_meta.schema.json
│   └── T001_xxx/ ~ T050_xxx/    # 正式 50 题
├── results/
│   ├── README.md                # 结果格式说明
│   ├── baseline/                # 每题基线结果 JSON
│   ├── trajectories/            # Agent 运行轨迹
│   ├── analysis/                # 统计与案例分析
│   └── logs/                    # 原始日志
└── reports/
    ├── contribution.md          # 团队分工与贡献（预填了领域分配）
    ├── cross_review.md          # 交叉审核记录
    ├── revision_log.md          # 题目修订记录
    └── baseline_summary.md      # 基线测试汇总与分析
```

## 五人分工一览

| 成员 | 编号范围 | 独占领域（每人 3 个） | 变化类型要求 |
| :--- | :--- | :--- | :--- |
| 成员 1 | T001–T010 | `annotation-qa`、`knowledge-index`、`compliance-redaction` | 每种变化类型 2 题 |
| 成员 2 | T011–T020 | `experiment-repro`、`stream-aggregation`、`data-pipeline` | 每种变化类型 2 题 |
| 成员 3 | T021–T030 | `incident-response`、`build-release`、`backup-cleanup` | 每种变化类型 2 题 |
| 成员 4 | T031–T040 | `scheduling`、`budget-contracts`、`warehouse-fulfillment` | 每种变化类型 2 题 |
| 成员 5 | T041–T050 | `repo-maintenance`、`localization-resources`、`approval-workflow` | 每种变化类型 2 题 |

每题的具体 `(domain, change_type)` 分配模式见方向清单第 3.2 节，`validate.py --require-50` 会强制校验。

## 全组统一测评 · Pi

正式基线统一使用 Pi 1.12.0、`deepseek/deepseek-flash`、思考关闭、每题最多 100 次工具调用。题目运行时限取自 `requires.timeout_sec`。使用已登录 DeepSeek 的 Pi CLI，凭据由 Pi 管理。详见 [安装、服务接入和结果判读](scripts/pi/README.md)。

```sh
python scripts/run_pi.py --all --preflight
python scripts/run_pi.py --require-50 --run team-v1
python scripts/check_pi.py team-v1
```

第一条离线检查本地已有题目。第二条仅在 T001–T050 齐备时运行并消耗 API 额度。第三条离线复核。按成员试跑可用 `python scripts/run_pi.py --tasks T001 T002 --run member1-trial`。

## 快速开始

1. 查看示范题 `tasks/_example/`，跑通工具链：
   ```bash
   python scripts/smoke_test.py tasks/_example
   python scripts/validate.py
   ```
2. 复制模板创建新题（编号与领域必须符合你的分配）：
   ```bash
   cp -r tasks/_template tasks/T001_my-annotation-task
   ```
3. 依次完成 `task.md`、`meta.json`、`input/`、`trigger.py`、`verify.py`、`solution/`。
4. 自检与冒烟测试：
   ```bash
   python scripts/validate.py T001
   python scripts/smoke_test.py tasks/T001_my-annotation-task
   ```
5. 手动模拟一次运行（可选）：
   ```bash
   python harness/task_env.py init --task tasks/T001_xxx --workspace tmp/T001
   python harness/task_env.py trigger --task tasks/T001_xxx --workspace tmp/T001 --tool-calls 3
   python harness/task_env.py verify --task tasks/T001_xxx --workspace tmp/T001
   ```
6. 全部完成后运行 `python scripts/validate.py --require-50`。

## 需要你完成的内容（速查）

| 位置 | 要做什么 |
| :--- | :--- |
| `tasks/T001_... ~ T050_.../task.md` | 写清目标、初始环境、硬约束、交付物；泛泛说明“环境可能变化”，不泄露具体变化 |
| `tasks/Txxx/input/` | 放齐 Agent 初始工作区所需的全部本地资源 |
| `tasks/Txxx/trigger.py` | 实现本题的动态变化注入（确定性、幂等） |
| `tasks/Txxx/verify.py` | 用 `harness/constraints.py` 验收最终状态与最新约束 |
| `tasks/Txxx/solution/` | 标准答案/参考解 + `apply.py`（供 smoke_test 验证正例） |
| `tasks/Txxx/meta.json` | 填写 domain、change_type、constraints、change（含触发阈值）等全部字段 |
| `harness/` | 成员 1、2 牵头评审与按需扩展（保持向后兼容） |
| `results/baseline/` | 记录 50 题基线测试结果（JSON），回填 meta.json 的 baseline |
| `results/trajectories/` | 保存 Agent 运行轨迹作为证据 |
| `results/analysis/`、`results/logs/` | 统计分析、至少 3 个代表性案例、原始日志 |
| `reports/contribution.md` | 确认成员姓名、领域认领、分工与贡献占比 |
| `reports/cross_review.md` | 按轮转交叉审核（1→2→3→4→5→1）并记录 |
| `reports/revision_log.md` | 记录问题 → 修订 → 复测 |
| `reports/baseline_summary.md` | 汇总基线结果与案例分析 |
| `docs/report/项目报告模板.md` → PDF | 撰写最终报告，提交命名 `组号_作业三` |

## 提交物清单

- [ ] 报告 PDF（命名为 `组号_作业三.pdf`）
- [ ] 50 道题目及输入资源（`tasks/`）
- [ ] 标准答案、触发脚本与验收脚本（`tasks/*/trigger.py`、`verify.py`、`solution/`）
- [ ] 基线测试结果与 Agent 运行轨迹（`results/`）
- [ ] 团队成员贡献记录（`reports/contribution.md`）
- [ ] 可复现说明：本 README、`docs/` 与 `harness/README.md`
