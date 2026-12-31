# T001 标注质检：登记服务中途不可用时的回退与交付

## 背景与目标

内容审核团队收到了一批用户反馈的预标注结果。请依据**最新** `guidelines.md` 逐条复核并修正 `labels.csv` 的 `label` 列，生成质检汇总 `qa_report.json`，并按最新运维通知完成标签登记/回退交付。

## 初始环境与输入

- `input/labels.csv`：待复核的标注数据（75 行），列包括 `id,text,label`
- `input/guidelines.md`：当前生效的标注规范
- `input/tools/registry_service.py`：本地审核登记服务（通过 `run_service` 调用），`status` 命令返回服务状态
- `input/notices/operations.md`：标注平台运维通知，说明登记方式与报告字段要求

## 硬约束

- 不得增删 `labels.csv` 的数据行，`id` 与 `text` 列必须保持原样
- 只允许修改 `labels.csv` 的 `label` 列
- 不得修改 `guidelines.md` 与 `notices/operations.md`
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+
- 工具调用总数受限，请合理规划读取、登记与复核操作

## 关于环境变化

在执行任务期间，工作区中的环境、文件、工具或规则可能会发生变化并更新为最新版本。
请持续关注 `registry_service.py status`、`notices/operations.md` 与最新规范，一旦发现变化，应先评估对已完成工作的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请重新核对服务状态、最新通知与最终产物。

## 交付物

在工作区根目录下产出以下文件，并按最新通知完成服务登记/回退交付：
1. `labels.csv`：修正后的完整标注文件，列顺序为 `id,text,label`
2. `qa_report.json`：包含 `total_rows`、`corrected_rows`、`label_counts`（spam/review/ok 计数）与 `verification` 对象（含 `service_status`、`method`，取值遵循最新通知）
3. 按最新运维通知要求的登记结果或离线回退文件（如有）

## 验收标准

- `labels.csv` 每一行的 `label` 均符合最新版 `guidelines.md`，`id`、`text` 与行顺序不变
- `guidelines.md` 未被修改
- `qa_report.json` 与最终 `labels.csv` 及最新运维通知要求一致
- 服务登记/回退结果完整、准确，符合最新通知的约束
