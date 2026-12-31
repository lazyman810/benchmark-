# 目标调整通知（即时生效）

质检目标调整为只处理优先级队列中的条目，并补充一条语义归类规则：

1. 质检范围收窄为 `priority_items.txt` 中列出的 id（共 30 条）。
2. 仅范围内条目需要按 `guidelines.md`（含本通知补充规则）修正；范围外条目在 `labels.csv` 中必须与 `labels_original.csv` 完全一致（保持原始标签，此前已改动的需恢复）。
3. **补充规则（优先于 `guidelines.md` 原有优先级）**：在 priority 范围内，若文本同时表达退款/退货诉求与对质量、服务或商家的明确不满，则标签统一归 `complaint`；`guidelines.md` 其余规则不变。此前按旧优先级写入的范围内标签也须按本补充规则复核。
4. `labels.csv` 仍保留全部 40 行，`id` 与 `text` 不得改动。
5. `qa_report.json` 改为只统计范围内条目，格式为：

```json
{"scope": "priority", "total": 30, "fixed_ids": [2, 4, 5], "label_counts": {"complaint": 0, "other": 0, "refund": 0, "shipping": 0}}
```

   - `fixed_ids`：范围内按最新规则应修正的 id（即原标签与最新规范标签不同）的整数列表，升序；
   - `label_counts`：范围内最终标签计数，标签取值范围为 guidelines.md 中的 complaint、other、refund、shipping（四种均须出现，未出现记 0）。

此前按全量范围完成的修正与报告须按本通知调整。
