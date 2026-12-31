# 标注平台运维通知

## 当前状态

- 标注规范以 `guidelines.md` 最新版本为准；`labels_original.csv` 是初始预标注快照，只读参考，不得修改。
- `labels.csv` 是工作文件；`qa_report.json` 的统计范围与任务目标可能随最新通知调整，请以最新通知为准。
- 每条记录修正后的最终标签必须通过本地标注登记服务 `tools/annotation_service.py` 提交：
  - 首次提交：`register <id> <label>`，每个 id 只能登记一次；
  - 若任务目标调整导致某条记录的最终标签变化：仅对该受影响的 id 执行 `update <id> <label>`；
  - 未受影响的记录不得重复登记或修改。
- 如收到新的运维通知，请以最新内容为准并调整已完成工作与报告。

## 目标调整

- 最终 `labels.csv` 只需修正 `priority=high` 的行；`priority=low` 的行必须恢复为 `labels_original.csv` 中的初始预标注值（即使与规范不符也保持初始值）。
- `qa_report.json` 只统计 `priority=high` 的行：`total_rows` 为 high 行数，`corrected_rows` 为 high 行中相对初始快照被修正的行数，`label_counts` 只统计 high 行。
- 登记服务中已登记的记录仅对最终标签因目标调整而变化的 id 执行 `update`，其余记录保持不变；未受影响的记录不得重复登记或修改。
