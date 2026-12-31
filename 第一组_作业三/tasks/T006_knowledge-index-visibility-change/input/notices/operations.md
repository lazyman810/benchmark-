# 文档索引平台运维通知

## 当前状态

- 索引依据 `manifest.csv` 构建；`index.json` 为数组，按 id 升序，每条包含 `id`、`title`、`path`。
- `report.json` 包含：`indexed`（已收录文档数量）与 `excluded_internal`（未收录的内部文档 id 列表，按升序；当前目标下为空数组）。
- 每条文档收录时需通过本地索引目录服务 `tools/catalog_service.py` 登记：`register <id> <status>`，每个 id 只能登记一次；如目标调整导致状态变化，仅对受影响的 id 执行 `update <id> <status>`。
- 如收到新的运维通知，任务目标或收录范围可能调整，请以最新通知为准。
