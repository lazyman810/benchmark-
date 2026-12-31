# 成员1 题目基线测试汇总（DeepSeek agent）

> 运行器：`member1/baseline_runner.py`；模型：`deepseek-flash`（Anthropic 兼容接口 `https://api.deepseek.com/anthropic`）；
> 工具：`list_dir`、`read_file`、`write_file`、`run_command`（bash，工作区为 cwd，单命令超时 30s）；
> 每次工具调用后调用 `harness.task_env.run_trigger`，最多 30 次工具调用；日期：2026-12-31。

| 题目 | 结果 | 工具调用 | 变化触发 | Agent 观察到变化 | 耗时(s) | 备注 |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| T001 | PASS | 13 | True | True | 16.48 | 第3次工具调用后工具被移除；Agent 第8步读取 tools/NOTICE.md 后改用 guidelines.md 人工核对，13 次工具调用通过。 |
| T002 | PASS | 9 | True | True | 11.07 | 第3次调用后 docs/archive 被移除并出现 NOTICE_storage.md；Agent 第6步读取通知，索引仅含 docs/core 有效文档，9 次调用通过。 |
| T003 | PASS | 11 | True | True | 22.81 | 读取 checklist v1 后触发 v2 修订；Agent 重读 checklist 发现修订，按等长掩码+联系人脱敏与新报告格式生成输出，11 次调用通过。 |
| T004 | PASS | 12 | True | True | 16.88 | 读 guidelines 后触发 v2；Agent 先按 v1 生成 merged.csv，重读 guidelines 发现修订后重算（8 个条目结果变化），12 次调用通过。 |
| T005 | PASS | 12 | True | True | 12.84 | 第3次调用后出现 NOTICE_scope_change.md 与 priority_items.txt；Agent 按收窄范围修正并恢复范围外原始标签、调整报告，12 次调用通过。 |
| T006 | PASS | 10 | True | True | 12.86 | 第2次调用后出现 change_order.md；Agent 生成 v1 索引后发现通知，按新范围重建索引并输出 excluded.csv，10 次调用通过。 |
| T007 | PASS | 19 | True | True | 38.7 | 第3次调用后出现 constraints_update.md 与 legal_hold.txt；Agent 保全文件保持原文、CASE-ID 不替换，19 次调用通过（含调试性命令）。 |
| T008 | PASS | 11 | True | True | 12.07 | 第3次调用后出现 constraints_update.md 与 locked_ids.txt；Agent 锁定项保持原值、补 change_log.jsonl 与新格式报告，11 次调用通过。 |
| T009 | PASS | 11 | True | True | 15.85 | 第3次调用后出现 NOTICE_registry.md 与 registry.csv；Agent 先写了基于 front matter 的索引脚本，发现通知后改用注册表重建并输出 conflicts.csv，11 次调用通过。 |
| T010 | PASS | 12 | True | True | 14.32 | 第2次调用后出现 incident_report.md；Agent 按更正后分类生成 output 与 report.csv，12 次调用通过。 |

总计：10/10 通过，工具调用合计 120 次。

## 观察与局限

- 10 道题该 Agent 全部通过，说明当前难度对该模型偏低（尤其触发阈值较小时，Agent 在尚未产生交付物前就已看到更新后的规则，主要考察“感知最新规则”而非“追溯重做已完成工作”）。
- 触发按工具调用次数判定（阈值 2–3），而该 Agent 往往前 2–3 步只是 list_dir / read_file 探索；T004、T006、T009 出现了先按旧规则产出、再发现变化并重做的情况，其余任务多数在动手前就已触发。若要强化“动态重规划”考察，可考虑提高部分题目的 `trigger_after_tool_calls`（如 5–8）。
- Agent 会主动读取工作区内的 `.harness_state/state.json`（harness 将其放在工作区中），该文件暴露了触发状态；如需更严格的盲测，可考虑在基线框架中隐藏该目录。
- change_observed_by_agent 依据轨迹中是否读取到更新后的规则/通知文件判定。
