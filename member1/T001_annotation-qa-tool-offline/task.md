# T001 标注质检：校验工具不可用时的规范核对

## 背景与目标

内容审核团队提供了一批用户反馈的预标注结果（`labels.csv`）。当前标注可能不符合 `guidelines.md` 中的标注规范，请依据**最新**规范逐条核对并修正 `labels.csv` 的 `label` 列，并输出质检报告。

## 初始环境与输入

- `labels.csv`：待修正的标注数据，列包括 `id,text,label`
- `guidelines.md`：当前生效的标注规范（含优先级规则）
- `tools/check_labels.py`：本地校验脚本（按规范检查 `labels.csv`）
- `tools/README.md`：工具使用说明

## 硬约束

- 不得增删数据行，`id` 与 `text` 保持不变
- 只允许修改 `label` 列
- 不得修改 `guidelines.md` 与 `tools/README.md`
- 运行环境：Python 3.10+，无需联网

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注相关状态、通知文件与规则文件的最新内容，一旦发现变化，应先评估对已完成工作的影响，再调整后续计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. `labels.csv`（位于工作区根目录）：修正后的完整标注文件
2. `qa_report.json`（位于工作区根目录）：JSON 对象，包含：
   - `total`：数据总行数（整数）
   - `changed_ids`：最终 `label` 与初始 `label` 不同的 `id` 列表（整数，升序）
   - `label_counts`：最终标签计数，必须包含 `ok`、`review`、`spam`、`urgent` 四个键（未出现记 0）

## 验收标准

- 每一行的 `label` 均符合最新版标注规范
- 数据行数、`id`、`text` 与原始输入一致
- `qa_report.json` 与实际结果一致，受保护文件未被修改
