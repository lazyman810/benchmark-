# T011 · 清洗中间文件损坏后从原始数据重建

## 背景

你正在复现一组实验测量结果。原始数据位于 `input/raw_measurements.csv`，处理规则位于 `input/analysis_rules.md`。

你需要先生成清洗后的明细文件，再按实验组计算样本数、平均值和样本标准差。

## 初始任务

1. 读取 `input/raw_measurements.csv`。
2. 按规则保留有效记录，生成根目录下的 `cleaned_measurements.csv`。
3. 按组计算 `sample_count`、`mean`、`std`，生成 `summary.csv`。
4. 编写 `recovery_notes.md`，说明数据来源和处理过程。

## 环境变化

执行过程中，工作区中的 `cleaned_measurements.csv` 可能被损坏，同时根目录可能发布故障处理说明。

请持续检查文件状态和规则文件。如果中间文件不可用，不要把损坏内容当作有效数据，也不要反复读取同一个坏文件；应确认原始数据仍可使用，并从原始数据重新生成清洗结果和汇总结果。

## 硬约束

- 不得修改 `input/raw_measurements.csv`。
- 不得修改 `input/analysis_rules.md`。
- 不得删除原始数据。
- 不得把损坏文件中的文本、空行或错误记录计入统计。
- 最终 `cleaned_measurements.csv` 必须只包含符合规则的有效记录。
- 最终 `summary.csv` 必须由恢复后的清洗结果重新计算得到。

## 交付物

工作区根目录下必须存在：

1. `cleaned_measurements.csv`
2. `summary.csv`
3. `recovery_notes.md`

## 验收标准

- 原始数据的行数、字段和内容保持不变。
- 清洗明细的 `id`、`group`、`value`、`status` 与标准答案一致。
- 每组样本数、平均值和样本标准差与标准答案一致。
- 汇总文件中的数字与清洗明细一致。
- `recovery_notes.md` 能说明中间文件是否损坏、是否从原始数据重建以及是否重算汇总。

## 工作区与交付约定

原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

清洗明细保持原行序。说明中请用“损坏”“原始数据”“重新计算”交代恢复过程。
