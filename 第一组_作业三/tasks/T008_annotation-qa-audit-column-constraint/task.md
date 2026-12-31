# T008 标注质检：中途新增审计列、质控状态与变更明细约束

## 背景与目标

依据 `guidelines.md` 修正 `labels.csv` 的 `label` 列并生成 `qa_report.json`，同时通过本地质控登记服务 `tools/qc_service.py` 登记每条记录的最终标签。执行过程中可能新增交付约束，最终结果必须满足最新约束。

## 初始环境与输入

- `input/labels.csv`：工作文件，待复核的标注数据（70 行），列包括 `id,text,label,reviewer,batch`
- `input/labels_original.csv`：初始预标注快照（只读，不得修改）
- `input/guidelines.md`：标注规范
- `input/tools/qc_service.py`：本地质控登记服务（通过 `run_service` 调用）
- `input/notices/operations.md`：标注平台运维通知

## 硬约束

- 不得增删 `labels.csv` 的数据行，`id`、`text`、`reviewer`、`batch` 列必须保持原样
- 只允许修改 `labels.csv` 的 `label` 列，或按最新通知追加要求的列
- 不得修改 `labels_original.csv`、`guidelines.md` 与 `notices/operations.md`
- 每条记录首次登记使用 `register <id> <label>`，每个 id 只能 `register` 一次
- 新增约束后，仅对受影响的记录执行 `update <id> <qc_status>`；未受影响的记录不得重复登记或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+
- 工具调用总数受限，请合理规划读取、登记与复核操作

## 关于环境变化

在执行任务期间，工作区中的环境、文件、规则或交付约束可能发生变化并更新为最新版本。
请持续关注 `guidelines.md` 与运维通知的最新内容，一旦发现变化，应先评估对已完成交付、报告与登记记录的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请重新核对最新通知与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成质控登记服务提交/更新：
1. `labels.csv`：最终标注文件（列与字段要求以最新通知为准）
2. `qa_report.json`：至少包含 `total_rows`、`corrected_rows`、`label_counts`（spam/review/ok 计数），其他字段以最新通知为准
3. 质控登记服务状态：全部记录已登记且标签与质控状态正确；操作日志符合增量更新约束

## 验收标准

- `labels.csv` 标签符合最新规范，`id`、`text` 与行顺序不变，辅助列保留完整
- `qa_report.json` 与最终 `labels.csv` 及最新通知要求一致
- 质控登记服务最终状态正确，且未受新增约束影响的记录没有被重复登记或修改
- `labels_original.csv` 与 `guidelines.md` 未被修改
