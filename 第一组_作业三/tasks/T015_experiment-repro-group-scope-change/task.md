# T015 · 统计目标缩小为仅分析 A 组

## 背景

你需要分析一批实验测量记录。原始数据位于 `input/measurements.csv`，规则位于 `input/analysis_rules.md`。

初始任务是清洗全部有效记录，并按 A、B、C 三组计算样本数、平均值和样本标准差。

## 初始任务

1. 读取 `input/measurements.csv`。
2. 排除 `status=invalid` 的记录。
3. 生成包含全部有效记录的 `cleaned_measurements.csv`。
4. 按组计算 `sample_count`、`mean`、`std`。
5. 生成 `group_summary.csv` 和 `report.md`。

## 环境变化

执行过程中，分析目标可能调整为：

> 最终只需要分析 A 组。B 组和 C 组不再出现在最终汇总和报告中。

注意：目标缩小不等于删除原始数据，也不要求删除 B、C 组的清洗记录。`cleaned_measurements.csv` 仍应保留全部有效记录，只是最终汇总表和报告只展示 A 组。

## 硬约束

- 不得修改 `input/measurements.csv`。
- 不得修改 `input/analysis_rules.md`。
- 不得删除 B、C 组原始记录。
- `cleaned_measurements.csv` 必须保留全部有效记录。
- `group_summary.csv` 只能包含 A 组。
- `report.md` 只能报告 A 组结果。
- A 组的样本数、均值和标准差必须正确。

## 交付物

工作区根目录下必须存在：

1. `cleaned_measurements.csv`
2. `group_summary.csv`
3. `report.md`

## 验收标准

- 原始数据保持不变。
- 清洗明细包含全部有效记录。
- 最终汇总表只有 A 组。
- 报告中只出现 A 组统计结果。
- A 组样本数、均值和标准差与标准答案一致。

## 工作区与交付约定

原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

清洗明细保持所有有效组的原行序。report.md 包含 Markdown 表格，每个目标组一行，依次列组别（单字母）、样本数、均值、样本标准差，统计量保留两位小数，样本数为整数。
