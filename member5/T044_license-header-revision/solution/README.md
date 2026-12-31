# T044 参考解

`apply.py` 只在规范已更新为 v2 后使用：

1. 对 `services/**`、`scripts/**`、`tools/**`、`tests/**` 的全部 `.py`，保留可选 shebang，把开头的 MIT 许可证头替换为 `Apache-2.0` 两行头；原先无头的文件补入同样两行头。
2. `generated/**` 与 `vendor/**` 是 v2 的豁免目录，从题目输入恢复初始内容（即使此前曾被加上 MIT 头）。
3. 不改动代码正文，只更改许可证头，并运行 `python -m unittest discover -s tests` 保持行为。

`expected/` 是参考解在触发后得到的完整期望工作区，供验收器做逐行文本比较。
