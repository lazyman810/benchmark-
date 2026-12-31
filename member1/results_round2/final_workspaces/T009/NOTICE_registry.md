# 权威注册表通知

内容管理系统导出权威注册表 `registry.csv`（新到信息）。经核对，部分文档的 front matter 与注册表不一致，请以注册表为准修正索引：

1. 最终 `index.json` 仅收录 `registry.csv` 中 `status` 为 `active` 的文档；`id`、`title`、`version`、`path` 均取注册表值（`version` 以整数输出），按 `id` 升序。
2. 对每个 `status` 为 `active` 的文档，若其 front matter 的 `id`、`title`、`version` 任一项与注册表不同，须在 `conflicts.csv` 中为每个不一致字段各记一行，列 `path,field,frontmatter,registry`；`field` 取值为 `id`、`title` 或 `version`；按 `path`、`field` 升序。
3. `status` 为 `withdrawn` 的文档不进入索引，也不写入 `conflicts.csv`。
4. 不得修改 `docs/` 下文档与 `rules.md`；此前按 front matter 建立的索引须按本通知修正。
5. 若工作区存在 `registry_erratum.csv`（列 `path,field,value`），其中列出的更正优先于 `registry.csv` 的对应值；索引与冲突判定均使用更正后的注册表值。
