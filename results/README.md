# 实验结果目录

| 目录 | 放什么 | 命名约定 |
| :--- | :--- | :--- |
| `baseline/` | 每道题的基线测试结果记录 | `T001_baseline.json`（格式见下） |
| `trajectories/` | Agent 完整运行轨迹（消息、工具调用、输出） | `T001_trace.jsonl` 或 `T001_trace.txt` |
| `analysis/` | 统计脚本输出、图表、典型案例分析 | `fig_*.png`、`case_study_*.md` |
| `logs/` | 原始运行日志、环境信息 | `T001_run.log`、`env.txt` |

## baseline JSON 格式示例

`results/baseline/T001_baseline.json`：

```json
{
  "task_id": "T001",
  "model": "基线模型名称与版本",
  "framework": "Agent 框架与配置",
  "date": "2026-12-16",
  "passed": false,
  "score": 0.0,
  "duration_sec": 123.4,
  "trajectory": "results/trajectories/T001_trace.jsonl",
  "verify_output": "FAIL: 输出内容正确 - 期望 ...，实际 ...",
  "notes": "失败原因初步观察"
}
```

## 重要要求

- 基线测试记录必须真实：不得编造实验数据或运行轨迹。
- 所有题目尽量使用**统一的 Agent 框架、工具权限和运行预算**，并在实验设置中写明。
- 修改题目后保留旧版本记录，并在 `reports/revision_log.md` 中说明修订与复测结果。
