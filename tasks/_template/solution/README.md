# 标准答案 / 参考解

放在此目录的内容：

- `expected_*.json` / `expected_*.csv` 等标准答案（`verify.py` 会读取）
- `apply.py`：把参考解应用到 `<workspace>` 的脚本（供 `scripts/smoke_test.py` 验证正例通过）
  - 调用方式：`python solution/apply.py --workspace <workspace>`
- 必要时的受保护文件基线快照（如 `protected_baseline/`）
- 开放式题目的评分细则 `rubric.md`
