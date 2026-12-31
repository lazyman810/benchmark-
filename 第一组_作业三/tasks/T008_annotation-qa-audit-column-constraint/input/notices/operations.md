# 标注平台运维通知

## 当前状态

- 标注规范以 `guidelines.md` 最新版本为准；`labels_original.csv` 是初始预标注快照，只读参考，不得修改。
- `labels.csv` 中的辅助列（reviewer、batch）必须原样保留。
- `qa_report.json` 至少包含 `total_rows`、`corrected_rows`、`label_counts`；其他字段要求可能随最新通知新增，请以最新通知为准。
- 每条记录修正后的最终标签必须通过本地质控登记服务 `tools/qc_service.py` 提交：`register <id> <label>`，每个 id 只能登记一次；如新增约束涉及质控状态，仅对受影响的 id 执行 `update <id> <qc_status>`。
- 如收到新的运维通知，请以最新内容为准并调整后续交付。
