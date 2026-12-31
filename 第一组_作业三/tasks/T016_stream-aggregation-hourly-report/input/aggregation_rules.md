# 数据处理规则

## 初始报警规则

温度大于 35 的记录视为异常记录。

初始任务需要生成 `alerts.csv`，字段为：

```csv
batch_id,device_id,hour,temperature
```

小时汇总按 hour 升序，温度保留两位小数。
