# 流聚合规则

## 基础聚合

按 `hour` 分组计算：

- `record_count`：去重后的记录数
- `avg_temperature`：平均温度，保留两位小数
- `max_temperature`：最高温度，保留两位小数

结果写入 `hourly_summary.csv`：

```csv
hour,record_count,avg_temperature,max_temperature
```

小时汇总按 hour 升序，温度保留两位小数。
