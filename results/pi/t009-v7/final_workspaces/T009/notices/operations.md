# 文档索引平台运维通知

## 当前状态

- 索引登记服务 tools/conflict_service.py 的 `status` 命令返回当前权威状态与冲突披露（**始终以最新一次 status 输出为准**）。
- 对 `docs/core/` 下每个文档生成 `index.json` 条目：`id` 为文件名去扩展名，`title` 为第一行去掉 `# `，`path` 为相对路径，按 id 升序；生成 `report.json`：`indexed`（索引条目数）与 `conflicts`（冲突条目 id，升序；无冲突时为空数组）。
- 索引登记服务：每条记录执行 `register <id> <title>`（每个 id 一次）；`status` 初始为 `ok`，如返回冲突（给出 id、新 title、新 path），需按冲突信息更新 `index.json` 对应条目的 `title` 与 `path`，在 `report.json` 的 `conflicts` 中记录该 id，并对该记录执行 `update <id> <新 title>`；未受影响的记录保持不变。
- 交付前请再次查询 `status` 确认最新状态与冲突披露。
