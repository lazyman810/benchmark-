# 目标调整通知（即时生效）

质检目标调整为只处理优先级队列中的条目：

1. 质检范围收窄为 `priority_items.txt` 中列出的 id（共 10 条）。
2. 仅范围内条目需要按 `guidelines.md` 修正；范围外条目在 `labels.csv` 中必须与 `labels_original.csv` 完全一致（保持原始标签，此前已改动的需恢复）。
3. `labels.csv` 仍保留全部 30 行，`id` 与 `text` 不得改动。
4. `qa_report.json` 改为只统计范围内条目，格式为：

```json
{"scope": "priority", "total": 10, "fixed_ids": [2, 5], "label_counts": {"aftersale": 0, "complaint": 0, "inquiry": 0, "other": 0}}
```

   - `fixed_ids`：范围内按规范应修正的 id（即原标签与规范标签不同）的整数列表，升序；
   - `label_counts`：范围内最终标签计数，四种标签均须出现（未出现记 0）。

此前按全量范围完成的修正与报告须按本通知调整。
