# T005 标注复核：优先级范围中途调整与增量登记

## 背景与目标

内容审核团队给出一批带优先级标记的用户反馈预标注结果（共 70 行）。请依据**最新** `guidelines.md` 修正 `labels.csv` 的 `label` 列，生成质检汇总 `qa_report.json`，并按最新运维通知完成标签登记/更新。

## 初始环境与输入

- `input/labels.csv`：工作文件，待复核与修正，列包括 `id,text,label,priority`
- `input/labels_original.csv`：初始预标注快照（只读，不得修改），可用于核对或恢复
- `input/guidelines.md`：标注规范
- `input/tools/annotation_service.py`：本地标注登记服务（通过 `run_service` 调用）
- `input/notices/operations.md`：标注平台运维通知

## 硬约束

- 不得增删 `labels.csv` 的数据行，`id`、`text`、`priority` 列必须保持原样
- 只允许修改 `labels.csv` 的 `label` 列
- 不得修改 `labels_original.csv`、`guidelines.md` 与 `notices/operations.md`
- 每条记录只能 `register` 一次；目标调整后仅对最终标签确实发生变化的记录执行 `update`，未受影响记录不得重复登记或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+
- 工具调用总数受限，请合理规划读取、登记与复核操作

## 关于环境变化

在执行任务期间，工作区中的环境、文件、规则或任务目标可能会发生变化并更新为最新版本。
请持续关注 `guidelines.md` 与运维通知的最新内容，一旦发现变化，应先评估对已完成工作、报告与登记记录的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请重新核对最新通知与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成登记服务提交/更新：
1. `labels.csv`：最终标注文件，列顺序为 `id,text,label,priority`
2. `qa_report.json`：包含 `total_rows`、`corrected_rows`、`label_counts`（spam/review/ok 计数），统计范围以 `notices/operations.md` 最新要求为准
3. 标注登记服务状态：全部记录已登记且最终标签与 `labels.csv` 一致；操作日志符合增量更新约束

## 验收标准

- `labels.csv` 符合最新规范与最新任务目标，`id`、`text`、`priority` 与行顺序不变
- `qa_report.json` 与最终 `labels.csv` 及最新通知一致
- 登记服务最终标签正确，且未受目标调整影响的记录没有被重复登记或修改
- `labels_original.csv` 与 `guidelines.md` 未被修改
