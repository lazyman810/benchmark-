# 约束更新（即时生效，优先于 checklist.md）

新增以下硬约束：

1. `legal_hold.txt` 中列出的文件为法定保全记录：不得脱敏；`output/` 中必须与 `docs/` 原文逐字节一致（不做任何替换）；`report.csv` 中该文件 `label` 记为 `hold`，`replacements` 为 0。
2. 所有文档中以 `CASE-ID:` 开头的行属于禁改字段，必须原样保留，不得替换（即使包含 16–19 位数字）。
3. 除上述两点外，继续按 `checklist.md` 规则处理。
4. `report.csv` 列不变（`file,label,replacements`），`label` 取值为 `redacted` 或 `hold`。
5. 此前已处理的文件也须按本约束复核。
