# 智能规划小组作业 —— Agent Benchmark（50 题）

课程作业三：组队构建高价值 Benchmark。本仓库用于统一管理 50 道题目的资源、评测脚本、基线测试记录、运行轨迹和项目报告。

> 作业原始要求见 [作业要求.md](作业要求.md)。

## 目录结构

```text
.
├── 作业要求.md                  # 原始作业要求
├── README.md                    # 本文件
├── docs/
│   ├── 题目编写指南.md          # 题目设计、meta.json 字段、verify.py 契约、质量检查清单
│   └── report/
│       └── 项目报告模板.md      # 学术论文结构的报告模板（含占位说明）
├── tasks/
│   ├── _template/               # 单题模板，复制后改名为 T001_xxx 使用
│   ├── schema/
│   │   └── task_meta.schema.json
│   └── T001_<slug>/             # 正式题目（目标 50 道，T001 ~ T050）
│       ├── task.md              # 任务描述（给 Agent / 评审者看）
│       ├── meta.json            # 题目元数据与状态（见 schema）
│       ├── input/               # 提供给 Agent 的初始资源（完整、自包含）
│       ├── solution/            # 标准答案 / 参考解（若有）
│       └── verify.py            # 验收脚本：退出码 0 = 通过，1 = 失败
├── scripts/
│   └── validate.py              # 仓库结构与题目完整性自检（stdlib，直接运行）
├── results/
│   ├── baseline/                # 每题的基线测试结果汇总（JSON / CSV）
│   ├── trajectories/            # Agent 运行轨迹（T001_trace.jsonl 等）
│   ├── analysis/                # 典型案例分析、统计图表
│   └── logs/                    # 原始运行日志
└── reports/
    ├── contribution.md          # 团队成员分工与贡献记录
    ├── cross_review.md          # 交叉审核记录
    ├── revision_log.md          # 题目修订记录（问题 → 依据 → 修改 → 复测）
    └── baseline_summary.md      # 基线测试汇总表与分析草稿
```

## 快速开始

1. 复制单题模板，按编号命名：
   ```bash
   cp -r tasks/_template tasks/T001_my-task
   ```
2. 填写 `task.md`、`meta.json`，放入 `input/` 资源，实现 `verify.py`。
3. 运行自检：
   ```bash
   python scripts/validate.py            # 检查所有已建题目
   python scripts/validate.py T001       # 只检查某一题
   ```
4. 完成基线测试后，把结果写入 `results/`，并在 `meta.json` 的 `baseline` 字段回填。

## 需要你完成的内容（速查）

| 位置 | 要做什么 |
| :--- | :--- |
| `tasks/T001_... ~ T050_.../task.md` | 写清任务描述、背景、约束、交付物格式 |
| `tasks/T001_.../input/` | 放齐 Agent 完成任务所需的全部输入资源（自包含、可复现） |
| `tasks/T001_.../meta.json` | 填分类、能力点、作者、审核人、环境依赖、状态等 |
| `tasks/T001_.../solution/` | 放标准答案或参考解（无法固定答案的题目放评分细则） |
| `tasks/T001_.../verify.py` | 实现自动化验收脚本（退出码 0/1） |
| `results/baseline/` | 记录全部 50 题的基线测试结果 |
| `results/trajectories/` | 保存 Agent 运行轨迹作为证据 |
| `results/analysis/` | 统计分析与至少 3 个代表性案例 |
| `results/logs/` | 保留原始日志 |
| `reports/contribution.md` | 团队分工与贡献 |
| `reports/cross_review.md` | 交叉审核记录 |
| `reports/revision_log.md` | 题目修订过程与复测结果 |
| `reports/baseline_summary.md` | 基线结果汇总与分析 |
| `docs/report/项目报告模板.md` → 导出 PDF | 最终项目报告，提交命名 `组号_作业三` |

## 提交物清单

- [ ] 报告 PDF（命名为 `组号_作业三.pdf`）
- [ ] 50 道题目及输入资源（`tasks/`）
- [ ] 标准答案 / 验收条件、评测脚本（`tasks/*/solution/`、`tasks/*/verify.py`）
- [ ] 基线测试结果与 Agent 运行轨迹（`results/`）
- [ ] 团队成员贡献记录（`reports/contribution.md`）
- [ ] 可复现说明：本 README + `docs/题目编写指南.md`
