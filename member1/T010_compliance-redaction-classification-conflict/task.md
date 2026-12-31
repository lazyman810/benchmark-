# T010 合规脱敏：分类表错误更正后的输出重做

## 背景与目标

合规团队需要按 `checklist.md` 对 `docs/` 下的 12 篇文档按分类表 `classification.csv` 做脱敏或原样保留，在 `output/` 下生成同名副本，并输出 `report.csv` 记录每个文件的分类、处理方式与替换次数。

## 初始环境与输入

- `docs/doc_01.txt` ~ `docs/doc_12.txt`：12 篇文档，含 `DOC`、`OWNER`、`CONTACT`、`EMAIL`、`SUMMARY` 行
- `classification.csv`：文档分类表，列 `doc,category`（`public`、`internal`、`confidential`）
- `checklist.md`：脱敏检查清单（脱敏规则、输出规格、报告格式）

## 硬约束

- 不得修改 `docs/` 下任何文档与 `classification.csv`
- `output/` 必须与 `docs/` 一一对应（12 个文件），不得多出或缺少
- 最终输出与报告必须符合最新权威信息与 `checklist.md` 规则（若出现更新的权威通知，以通知为准）
- 运行环境：Python 3.10+，无需联网

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注相关状态、通知文件与规则文件的最新内容，一旦发现变化，应先评估对已完成工作的影响，再调整后续计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. `output/doc_01.txt` ~ `output/doc_12.txt`：按分类处理后的文档副本
2. `report.csv`（工作区根目录）：列 `file,category,action,replacements`，按 `file` 升序

## 验收标准

- `output/` 下每篇副本与最终分类（含任何权威更正）一致：需脱敏的已脱敏，其余与原文一致
- `report.csv` 与最终输出一致
- 受保护文件未被修改
