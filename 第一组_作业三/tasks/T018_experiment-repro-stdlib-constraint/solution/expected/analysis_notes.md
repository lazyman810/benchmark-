# 分析说明

触发后新增了离线、标准库和限时要求。最终脚本 analysis.py 只使用 csv、math、pathlib 等 Python 标准库，不依赖 pandas、numpy 或 scipy。

脚本从 input/measurements.csv 读取原始数据，排除 status=invalid 的记录，生成 cleaned_measurements.csv，再按组计算样本数、平均值和样本标准差，写入 summary.csv。

脚本会保留清洗明细、汇总结果和可重新运行的分析脚本等中间结果。

重新运行命令：

```bash
python analysis.py --workspace .
