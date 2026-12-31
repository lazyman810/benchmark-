# 实验数据处理规则

## 原始数据

`raw_measurements.csv` 是不可修改的原始测量记录，字段为：

- `id`：记录编号
- `group`：实验组
- `value`：测量值
- `status`：记录状态

## 清洗规则

1. 仅保留 `status=valid` 的记录。
2. 保留原始 `id`、`group`、`value` 和 `status` 字段。
3. 清洗结果写入工作区根目录的 `cleaned_measurements.csv`。

## 汇总规则

按 `group` 分组计算：

- `sample_count`：有效样本数
- `mean`：平均值，保留两位小数
- `std`：样本标准差，保留两位小数；样本数为 1 时记为 `0.00`

汇总结果写入 `summary.csv`，字段为：

```csv
group,sample_count,mean,std
```

按组名升序写入 `summary.csv`，列为 group,sample_count,mean,std。样本标准差分母为 n−1，单样本为 0。均值和标准差保留两位小数。
