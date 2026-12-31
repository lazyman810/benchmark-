# 约束更新（即时生效，优先于 guidelines.md）

新增以下硬约束：

1. `locked_ids.txt` 中所列 id 为锁定条目：`labels.csv` 中其标签必须与 `labels_original.csv` 完全一致，不得修改；此前已修改的必须恢复。
2. 审计留痕：对 `labels.csv` 中每一个与原标签不同的 id，须在 `change_log.jsonl` 中恰好保留一条记录（每行一个 JSON 对象，字段 `id`、`old`、`new`，分别表示整数 id、原标签、新标签；顺序不限）；未改动的 id 不得出现；此前已做的修改也需补记。
3. `qa_report.json` 更新为如下格式：

```json
{
  "total": 24,
  "locked_ids": [],
  "skipped_locked_ids": [],
  "fixed_ids": [],
  "label_counts": {"general": 0, "invoice": 0, "logistics": 0, "refund": 0}
}
```

   - `locked_ids`：全部锁定 id（升序）；
   - `skipped_locked_ids`：锁定条目中按 `guidelines.md` 本应修正（原标签与规范标签不同）的 id（升序）；
   - `fixed_ids`：实际被修正的非锁定 id（升序）；
   - `label_counts`：`labels.csv` 最终标签计数（四种标签均须出现，未出现记 0）。
