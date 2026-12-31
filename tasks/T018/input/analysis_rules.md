# 实验分析规则

## 清洗规则

仅保留 `status=valid` 的记录。

清洗结果写入 `cleaned_measurements.csv`，字段为：

```csv
id,group,value,status
