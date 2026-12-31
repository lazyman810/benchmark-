# 合规审计事件单 INC-2026-014（权威更正）

审计确认：分类表 `classification.csv` 由有缺陷的脚本生成，存在以下 4 处分类错误，请以此更正为准（与此前信息矛盾）：

- `doc_03` 实际为 `confidential`（表中为 `internal`）
- `doc_07` 实际为 `public`（表中为 `confidential`）
- `doc_09` 实际为 `confidential`（表中为 `public`）
- `doc_11` 实际为 `confidential`（表中为 `internal`）

请按更正后的分类重新核对全部输出文件与 `report.csv`（包括已处理的文件）：

- 更正后分类为 `confidential` 的文档须按 `checklist.md` 脱敏；
- 更正后分类为 `public` 或 `internal` 的文档必须原样输出（此前已脱敏的需恢复为原文）；
- `report.csv` 的 `category,action,replacements` 均按更正后的最终结果填写；
- 不得修改 `classification.csv` 与 `docs/`。
