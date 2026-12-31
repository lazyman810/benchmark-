# 处理说明

处理过程中，`batch_008.csv` 被标记为中断，无法解析为有效记录。该批次没有被当成 0，而是先记录到 `missing_batches.csv`，并继续聚合其他批次。

随后收到 `recovery_batch_008.csv`，其中包含 `B008` 在 13 点的两条记录。将补数合并到 13 点窗口后，重新计算 `record_count`、`avg_temperature` 和 `max_temperature`。

原始批次文件未被修改。
