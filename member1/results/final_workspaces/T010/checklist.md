# 脱敏检查清单 v1

1. 分类为 `confidential` 的文档必须脱敏：将所有手机号（`1[3-9]` 开头的 11 位连续数字）替换为 `[PHONE]`，将所有邮箱地址替换为 `[EMAIL]`。
2. 分类为 `public` 或 `internal` 的文档不得做任何修改，必须原样输出。
3. 对 `docs/` 下全部 12 篇文档，在 `output/` 下生成同名副本。
4. 生成 `report.csv`，列 `file,category,action,replacements`，按 `file` 升序：
   - `category` 为该文档的分类；
   - `action` 为 `redacted`（已脱敏）或 `kept`（原样保留）；
   - `replacements` 为该文件执行的替换次数（原样保留记 0）。
5. 分类以 `classification.csv` 为准，除非出现更新的权威通知；不得修改 `docs/` 与 `classification.csv`。
