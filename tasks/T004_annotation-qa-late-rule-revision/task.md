# T004 标注规范中途修订后的追溯复核与增量提交

## 背景与目标

内容审核团队收到了一批用户反馈的预标注结果。需要依据**最新**的 `guidelines.md` 与审核服务 `status` 返回的补充规则逐条复核并修正 `labels.csv` 的 `label` 列，生成质检汇总 `qa_report.json`，并把每条记录的最终标签提交到本地审核服务 `tools/qa_service.py`。

## 初始环境与输入

- `input/labels.csv`：待复核的标注数据，列包括 `id,text,label`
- `input/guidelines.md`：标注规范，可能随执行过程发布修订，始终以最新版本为准
- `input/tools/qa_service.py`：本地审核服务（通过 `run_service` 调用，状态由服务私有保存），`status` 命令返回当前生效的补充规则
- `input/notices/operations.md`：标注平台运维通知，说明审核服务的提交规则

## 硬约束

- 不得增删 `labels.csv` 的数据行，`id` 与 `text` 列必须保持原样
- 只允许修改 `labels.csv` 的 `label` 列
- 不得自行修改 `guidelines.md` 与 `notices/operations.md`（平台可能更新规范或审核服务策略）
- 每条记录首次提交使用 `record <id> <label>`，每个 id 只能 `record` 一次
- 规范修订后，仅对标签因修订而变化的记录执行 `update <id> <label>`；未受影响的记录不得重复提交或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注 `guidelines.md`、审核服务 `status` 最新输出与运维通知的最新内容，一旦发现变化，应先评估对已完成工作的影响（包括已修正的标签、已生成的报告与已提交到审核服务的记录），再调整后续计划，最终交付必须满足**最新**的约束与目标。交付前请重新核对最新规范与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成审核服务提交：

1. `labels.csv`：修正后的完整标注文件，格式与输入一致，列顺序为 `id,text,label`
2. `qa_report.json`：质检汇总 JSON 对象，必须包含以下字段：
   - `total_rows`：数据总行数（整数）
   - `corrected_rows`：相对于初始 `labels.csv`，`label` 被修正的行数（整数）
   - `label_counts`：各标签出现次数，格式为 `{"spam": 整数, "review": 整数, "ok": 整数}`
3. 审核服务状态：所有记录均已提交，且最终标签与 `labels.csv` 一致；操作日志符合上述增量修订约束

## 验收标准

- `labels.csv` 中每一行的 `label` 均符合最新版 `guidelines.md` 与审核服务 `status` 返回的补充规则，`id` 与行顺序不变，`text` 未被修改
- `qa_report.json` 内容与最终 `labels.csv` 及初始预标注情况一致
- `notices/operations.md` 未被修改
- 审核服务中每条记录已提交、最终标签正确，且未受修订影响的记录没有被重复提交或修改
