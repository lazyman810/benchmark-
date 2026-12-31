# 实验分析规则

## 初始排除规则

仅排除 `status=invalid` 的记录。

保留的记录需要写入 `cleaned_measurements.csv`，字段保持为：

```csv
id,group,value,status
