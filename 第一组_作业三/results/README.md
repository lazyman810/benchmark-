# 实验结果目录

正式 Pi 结果在 `results/pi/<run>/` 下按批次隔离，见[执行与统计口径](../scripts/pi/README.md)。下文文件名相对于批次目录，旧结果保留原路径。

| 目录 | 放什么 | 命名约定 |
| :--- | :--- | :--- |
| `baseline/` | 每道题的基线测试结果记录 | `T001_baseline.json`（格式见下） |
| `trajectories/` | Agent 完整运行轨迹（消息、工具调用、输出、变化触发记录） | `T001_trace.jsonl` 或 `T001_trace.txt` |
| `analysis/` | 统计脚本输出、图表、典型案例分析 | `fig_*.png`、`case_study_*.md` |
| `logs/` | 原始运行日志、环境信息、变化触发日志 | `T001_run.log`、`env.txt` |

## baseline JSON 格式示例

`results/baseline/T001_baseline.json`：

```json
{
  "task_id": "T001",
  "model": "基线模型名称与版本",
  "framework": "Agent 框架与配置",
  "date": "2026-12-26",
  "passed": false,
  "score": 0.0,
  "duration_sec": 123.4,
  "tool_calls": 7,
  "change_triggered": true,
  "change_observed_by_agent": false,
  "trajectory": "results/trajectories/T001_trace.jsonl",
  "verify_output": "FAIL: ...",
  "notes": "失败原因初步观察（例如：未发现规则文件已更新，仍按旧规则处理）"
}
```

## 基线测试要求

- 所有题目使用**统一的 Agent 框架、工具权限和运行预算**，并在 `reports/baseline_summary.md` 实验设置中写明。
- 运行框架须按 `harness/README.md` 的契约调用 `harness/task_env.py`：
  1. `init` 初始化工作区；
  2. 每次工具调用后通过 `run_step` 处理单次、分阶段或进度变化；
  3. 结束后调用 `verify` 获取退出码。
- `change_triggered` 记录动态变化是否实际触发（可从 `<workspace>/.harness_state/state.json` 读取）；`change_observed_by_agent` 结合轨迹人工判断。
- 基线测试记录必须真实，不得编造数据或轨迹；修改题目后保留旧版本记录并在 `reports/revision_log.md` 说明修订与复测。
