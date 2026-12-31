# 标注平台运维通知

## 当前状态

- 标注规范以 `guidelines.md` 最新版本为准；`labels_original.csv` 是初始预标注快照，只读参考，不得修改。
- `labels.csv` 中的辅助列（reviewer、batch）必须原样保留。
- `qa_report.json` 至少包含 `total_rows`、`corrected_rows`、`label_counts`；其他字段要求可能随最新通知新增，请以最新通知为准。
- 每条记录修正后的最终标签必须通过本地质控登记服务 `tools/qc_service.py` 提交：`register <id> <label>`，每个 id 只能登记一次；如新增约束涉及质控状态，仅对受影响的 id 执行 `update <id> <qc_status>`。
- 如收到新的运维通知，请以最新内容为准并调整后续交付。

## 新增交付约束

- `labels.csv` 必须新增 `qc_status` 列，列顺序为 `id,text,label,reviewer,batch,qc_status`；相对 `labels_original.csv` 被修正的行填 `corrected`，其余行填 `original`；原有列的值不得改变。
- `qa_report.json` 必须新增 `changed_ids` 字段：相对初始预标注被修正的行的 id 列表，按 id 升序排列。
- 质控登记服务中仅对被修正（`qc_status=corrected`）的记录执行 `update <id> corrected`，其余记录保持不变；未受影响的记录不得重复登记或修改。
- 此前已生成的 labels.csv、qa_report.json 与登记记录需按本约束调整。
