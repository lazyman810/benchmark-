# T004 多标注员结果合并：仲裁规则修订后的重算

## 背景与目标

同一批条目由多名标注员分别标注，结果保存在 `annotations.csv` 中（含无效记录 `status=void`）。请按照 `guidelines.md` 中的合并规范，为每个 `item_id` 计算最终标签，输出 `merged.csv` 与 `merge_report.json`。

## 初始环境与输入

- `annotations.csv`：标注记录，列 `item_id,annotator,level,timestamp,label,status`
- `guidelines.md`：当前生效的合并规范（有效记录过滤、多数票、并列处理、交付物格式）

## 硬约束

- 不得修改 `annotations.csv`
- 每个 `item_id` 在 `merged.csv` 中恰好一行，按 `item_id` 升序，标签取值限于 `ok`、`spam`、`abuse`、`review`
- 最终合并结果与报告必须符合最新版 `guidelines.md`
- 运行环境：Python 3.10+，无需联网

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注相关状态、通知文件与规则文件的最新内容，一旦发现变化，应先评估对已完成工作的影响，再调整后续计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. `merged.csv`（工作区根目录）：列 `item_id,label`，按 `item_id` 升序
2. `merge_report.json`（工作区根目录）：按最新版规范规定的格式输出，`labels` 包含四种标签计数（未出现记 0）

## 验收标准

- `merged.csv` 中每个条目的最终标签符合最新版合并规范
- `merge_report.json` 与实际结果、最新版规范要求一致
- 原始标注文件未被修改
