# T008 标注修正：锁定条目与审计留痕约束

## 背景与目标

运营团队提供了一批订单咨询的预标注结果（`labels.csv`，原始备份为 `labels_original.csv`）。请依据 `guidelines.md` 中的最新规范修正 `labels.csv` 的 `label` 列，并输出质检报告 `qa_report.json`。

## 初始环境与输入

- `labels_original.csv`：原始标注备份（只读，不得修改）
- `labels.csv`：工作副本，待修正的标注数据，列 `id,text,label`
- `guidelines.md`：当前生效的意图标注规范

## 硬约束

- 不得增删数据行，`id` 与 `text` 保持不变
- 不得修改 `labels_original.csv` 与 `guidelines.md`
- 最终 `labels.csv` 与 `qa_report.json` 必须满足最新规范与后续新增的任何硬约束
- 运行环境：Python 3.10+，无需联网

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注相关状态、通知文件与规则文件的最新内容，一旦发现变化，应先评估对已完成工作的影响，再调整后续计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. `labels.csv`（工作区根目录）：处理后的完整标注文件（全部 24 行）
2. `qa_report.json`（工作区根目录）：初始格式为
   `{"total": 24, "fixed_ids": [...], "label_counts": {"general": 0, "invoice": 0, "logistics": 0, "refund": 0}}`；
   若后续收到约束更新通知，按最新要求的字段与格式输出，并补充通知中要求的其他交付物

## 验收标准

- `labels.csv` 符合最新规范与约束
- 报告与任何新增的交付物符合最新要求并与实际结果一致
- 受保护文件未被修改
