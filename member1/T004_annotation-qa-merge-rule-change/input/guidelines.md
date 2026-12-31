# 多标注员结果合并规范 v1

输入 `annotations.csv` 的列：`item_id,annotator,level,timestamp,label,status`；标签取值范围为 `ok`、`spam`、`abuse`、`review`。

合并规则：

1. `status` 为 `void` 的记录视为无效记录，不参与合并。
2. 对每个 `item_id`，在有效记录中统计各 `label` 出现次数，出现次数最多的 `label` 为最终标签。
3. 若最高票出现并列（两个或以上 label 票数相同且均为最高），最终标签为 `review`。
4. 每个 `item_id` 必须恰好输出一行。

交付物：

- `merged.csv`：列 `item_id,label`，按 `item_id` 升序；
- `merge_report.json`：`{"total_items": 16, "labels": {"abuse": 0, "ok": 0, "review": 0, "spam": 0}}`，`labels` 为四种标签的最终计数（未出现记 0），条目总数以实际输入为准。

规则以本文件最新内容为准。
