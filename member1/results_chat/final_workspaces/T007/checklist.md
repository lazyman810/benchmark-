# 合规脱敏清单 v1

交付方式：对 `docs/` 下每个文件生成 `output/<同名文件>`，并生成 `report.csv`。

规则（逐行处理）：

1. `CUSTOMER:` 行的值替换为 `[NAME]`。
2. `PHONE:` 行的值替换为 `[PHONE]`。
3. `CARD:` 行的值替换为 `[CARD]`。
4. 其余所有 16–19 位连续数字串（包括 `CASE-ID:` 行的编号）替换为 `[CARD]`。
5. 其他内容保持不变。

`report.csv` 列：`file,label,replacements`，按 `file` 升序；`label` 对每个文件记为 `redacted`，`replacements` 为该文件中的替换次数。
