# 实验分析规则

## 初始排除规则

仅排除 `status=invalid` 的记录。

保留的记录需要写入 `cleaned_measurements.csv`，字段保持为：

```csv
id,group,value,status
```

按组名升序写入 `summary.csv`，列为 group,sample_count,mean,std。样本标准差分母为 n−1，单样本为 0。均值和标准差保留两位小数。
