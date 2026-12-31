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


## 修订 v2（生效中）

本次修订**按批次生效**：以条目全部标注记录的 `timestamp` 日期作为该条目的批次日期。

1. 批次日期为 `2026-11-01` 的条目**仍按 v1 合并**，保持不变。
2. 批次日期为 `2026-11-02` 及之后的条目按以下规则合并（已按 v1 合并的须按 v2 重算）：
   - 先统计该条目有效记录数：少于 2 条的，最终标签为 `review`（低置信条目）；
   - 有效记录不少于 2 条时，若存在 `level` 为 `senior` 的有效记录，则只在 senior 有效记录中统计多数票；否则在全部有效记录中统计多数票；
   - 最高票并列时最终标签为 `review`（与 v1 相同）。
3. `merge_report.json` 在 v1 字段基础上增加 `low_conf_items`：按 v2 规则计算且有效记录少于 2 条的 `item_id` 列表（按 `item_id` 升序）。
