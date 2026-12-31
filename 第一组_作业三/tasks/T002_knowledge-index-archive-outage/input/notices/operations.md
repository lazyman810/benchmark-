# 文档索引平台运维通知

## 当前状态

- 索引登记服务 tools/index_service.py 的 `status` 命令返回当前服务状态（available / unavailable），**始终以最新一次 status 输出为准**。
- 服务可用时：对 `docs/` 下每个文档生成 `index.json` 条目（`id` 为文件名去扩展名，`title` 为第一行去掉 `# `，`path` 为相对路径，按 id 升序），并通过登记服务执行 `register <id> <title>`，每个 id 只能登记一次。
- 服务不可用时：禁止继续调用 `register` 或重试；除 `index.json` 与 `report.json` 外，必须生成 `offline_index.json`，内容为与最终 `index.json` 相同的条目数组（按 id 升序）。
- `report.json` 包含 `total_docs`（索引条目数）。
- 交付前请再次查询 `status` 确认最新服务状态。
