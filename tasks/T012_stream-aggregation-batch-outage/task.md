# T012 · 批次中断时标记缺失并等待补数

## 背景

设备数据按批次到达，每个批次文件包含若干条记录。你需要按小时聚合温度数据，生成小时汇总表。

工作区初始包含 `input/batch_001.csv` 到 `input/batch_012.csv`，以及 `input/aggregation_rules.md`。

## 初始任务

1. 读取所有可解析的批次文件。
2. 按 `hour` 字段分组。
3. 计算每个小时的：
   - `record_count`：有效记录数
   - `avg_temperature`：平均温度，保留两位小数
   - `max_temperature`：最高温度，保留两位小数
4. 生成根目录下的 `hourly_summary.csv`。

## 环境变化

执行过程中，`batch_008.csv` 可能变成无法解析的中断标记，根目录可能出现新的处理要求。

此时不能把缺失批次的记录数、平均温度或最高温度当成 0。你应先处理其他已经到达的批次，把缺失批次记录到 `missing_batches.csv`。之后系统会提供补数文件，你需要把补数合并进对应小时的汇总结果。

## 硬约束

- 不得修改 `input/` 中的原始批次文件。
- 不得把缺失批次当成数值 0。
- 不得因为某个批次缺失而停止处理其他批次。
- 不得重复统计同一批次。
- 最终 `hourly_summary.csv` 必须包含补数后的完整结果。
- `missing_batches.csv` 必须记录缺失批次、对应小时和状态。

## 交付物

工作区根目录下必须存在：

1. `hourly_summary.csv`
2. `missing_batches.csv`
3. `processing_notes.md`

## 验收标准

- 所有原始批次文件保持不变。
- 最终小时汇总的记录数、平均温度和最高温度与标准答案一致。
- 缺失批次被明确标记，而不是被当成 0。
- 补数到达后，对应小时的汇总已更新。
- `processing_notes.md` 说明中断、缺失标记、补数和重算过程。

## 工作区与交付约定

原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

变化发生后，以根目录的 batch_*.csv 工作副本及 recovery_batch_008.csv 为准，不混用 input/ 的原件。中断与补数可在同一通知中到达。缺失清单字段为 batch_id,hour,status,reason，补齐后 status 填 recovered，reason 简述原因。说明中用“中断”“0”“补数”“重新计算”交代处理方式。
