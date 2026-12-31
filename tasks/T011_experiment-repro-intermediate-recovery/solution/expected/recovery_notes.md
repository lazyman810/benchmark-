# 恢复说明

执行过程中，`cleaned_measurements.csv` 被损坏，无法作为合法 CSV 读取。原始文件 `input/raw_measurements.csv` 仍然完整，因此从原始数据重新筛选 `status=valid` 的记录，重建清洗明细。

随后使用重建后的明细重新计算各组样本数、平均值和样本标准差，并写入 `summary.csv`。原始数据未被修改。
