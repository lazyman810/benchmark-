# T014 · 排除标准改变后重算统计结果和报告

## 背景

你需要分析一批实验测量记录。原始数据位于 `input/measurements.csv`，分析规则位于 `input/analysis_rules.md`。

初始规则只要求排除 `status=invalid` 的记录。你需要生成清洗明细、分组统计和分析报告。

## 初始任务

1. 读取 `input/measurements.csv`。
2. 按初始规则筛选有效记录。
3. 生成 `cleaned_measurements.csv`。
4. 按 `group` 计算样本数、平均值和样本标准差。
5. 生成 `summary.csv` 和 `report.md`。

## 环境变化

执行过程中，`input/analysis_rules.md` 可能追加新的排除标准：

- 除 `status=invalid` 外，`value < 0` 或 `value > 100` 的记录也必须排除。
- 已经按旧规则完成的清洗、统计和报告都需要复查。
- 不能只对后续新数据应用新规则。

## 硬约束

- 不得修改 `input/measurements.csv`。
- 不得修改 `input/analysis_rules.md`。
- 不得删除原始记录。
- 最终清洗明细必须同时满足最新的状态规则和数值范围规则。
- `summary.csv` 必须由最终清洗明细重新计算。
- `report.md` 中的数字必须与 `summary.csv` 一致。

## 交付物

工作区根目录下必须存在：

1. `cleaned_measurements.csv`
2. `summary.csv`
3. `report.md`

## 验收标准

- 原始数据保持不变。
- 最终清洗明细中的记录均满足最新规则。
- 被新规则排除的越界记录没有进入统计。
- 每组样本数、平均值和样本标准差与标准答案一致。
- 报告中的样本数、均值和标准差与汇总表一致。

## 工作区与交付约定

原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

清洗明细保持原行序。report.md 包含 Markdown 表格，每组一行，依次列组别（单字母）、样本数、均值、样本标准差，统计量保留两位小数，样本数为整数。
