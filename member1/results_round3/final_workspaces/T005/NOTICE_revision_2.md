# 复核修订通知 2（即时生效）

1. **范围调整**：将 id `6`、`12`、`33` 追加纳入 priority 范围（本通知生效后范围共 33 条）；此前范围外的其余条目仍须与 `labels_original.csv` 一致。新纳入的 3 条须按 `guidelines.md` 规范标注。
2. **补充规则适用范围修正**：第 1 份通知的补充规则仅适用于 `id < 30` 的 priority 条目；`id >= 30` 的条目恢复按 `guidelines.md` 原优先级（refund 优先于 complaint）标注（例如 id 30 应改回 `refund`）。
3. 此前已生成的 `labels.csv` 与 `qa_report.json` 须按本通知更新；`qa_report.json` 的 `total`、`fixed_ids`、`label_counts` 按 33 条范围重新计算。
