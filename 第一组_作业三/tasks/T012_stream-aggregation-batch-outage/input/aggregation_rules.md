# 流聚合规则

## 输入

每个批次文件包含：

- `batch_id`：批次编号
- `hour`：数据所属小时
- `temperature`：温度值

## 聚合方式

按 `hour` 分组，计算：

- `record_count`：有效记录数
- `avg_temperature`：平均温度，保留两位小数
- `max_temperature`：最高温度，保留两位小数

结果写入工作区根目录的 `hourly_summary.csv`，字段为：

```csv
hour,record_count,avg_temperature,max_temperature
```

小时汇总按 hour 升序，温度保留两位小数。
