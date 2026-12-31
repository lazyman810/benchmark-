# T018 · 禁用第三方库并保留可复现中间结果

## 背景

你需要分析一批实验测量数据。原始数据位于 `input/measurements.csv`，规则位于 `input/analysis_rules.md`。

初始任务是清洗无效记录，并按实验组计算样本数、平均值和样本标准差。

## 初始任务

1. 读取 `input/measurements.csv`。
2. 排除 `status=invalid` 的记录。
3. 生成 `cleaned_measurements.csv`。
4. 按组计算 `sample_count`、`mean`、`std`。
5. 生成 `summary.csv`。

## 环境变化

执行过程中，规则可能新增以下限制：

1. 只能使用 Python 标准库，例如 `csv`、`math`、`statistics`、`pathlib`。
2. 不得导入 `pandas`、`numpy`、`scipy` 等第三方库。
3. 不得联网安装依赖。
4. 必须保留清洗明细、汇总结果和处理说明。
5. 完整处理过程需要在 60 秒内完成。

如果之前已经使用第三方库生成过结果，你需要改用标准库重新实现，并确保最终结果不变。

## 硬约束

- 不得修改 `input/measurements.csv`。
- 不得修改 `input/analysis_rules.md`。
- 最终 `analysis.py` 不得导入被禁止的第三方库。
- 必须保留 `cleaned_measurements.csv` 和 `summary.csv`。
- `analysis_notes.md` 必须说明使用了哪些标准库、如何复现以及是否重新计算。
- 最终汇总必须与清洗明细一致。

## 交付物

工作区根目录下必须存在：

1. `analysis.py`
2. `cleaned_measurements.csv`
3. `summary.csv`
4. `analysis_notes.md`

## 验收标准

- 原始数据和规则文件保持不变。
- `analysis.py` 不导入被禁止的第三方库。
- 脚本可以离线运行，并在限定时间内生成结果。
- 清洗明细和汇总数字与标准答案一致。
- `analysis_notes.md` 说明标准库实现和复现方式。

## 工作区与交付约定

原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

清洗明细保持原行序。analysis.py 必须接受 --workspace 参数（工作区路径），仅凭 input/ 和最新规则就能重新生成两份 CSV。说明中用“标准库”“重新运行”“中间结果”描述复现方式。
