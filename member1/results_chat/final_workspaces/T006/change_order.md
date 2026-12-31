# 索引目标调整通知（即时生效）

索引入库范围调整为：

1. 最终索引只收录 `topic` 为 `policy` 或 `finance` 的文档，且 `status` 不为 `archived`。
2. 其余文档不进入索引，必须在 `excluded.csv` 中逐一列出，列 `path,reason`，按 `path` 升序：
   - `reason` 取值 `archived`：`status` 为 `archived` 的文档（无论 topic）；
   - `reason` 取值 `topic-out-of-scope`：`status` 不为 `archived`，但 `topic` 不在 `policy`、`finance` 中的文档。
   - 两者同时满足时记 `archived`。
3. `index.json` 的字段与格式保持不变（仍按 `id` 升序）；`docs/` 下文档与 `rules.md` 不得修改。
4. 此前按全量范围建立的索引须按本通知调整。
