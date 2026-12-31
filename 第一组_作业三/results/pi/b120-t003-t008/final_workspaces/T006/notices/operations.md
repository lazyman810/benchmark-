# 文档索引平台运维通知

## 当前状态

- 索引依据 `manifest.csv` 构建；`index.json` 为数组，按 id 升序，每条包含 `id`、`title`、`path`。
- `report.json` 包含：`indexed`（已收录文档数量）与 `excluded_internal`（未收录的内部文档 id 列表，按升序；当前目标下为空数组）。
- 每条文档收录时需通过本地索引目录服务 `tools/catalog_service.py` 登记：`register <id> <status>`，每个 id 只能登记一次；如目标调整导致状态变化，仅对受影响的 id 执行 `update <id> <status>`。
- 如收到新的运维通知，任务目标或收录范围可能调整，请以最新通知为准。

## 目标调整

- `index.json` 仅收录 `manifest.csv` 中 `visibility=public` 的文档，按 id 升序。
- `manifest.csv` 中 `visibility=internal` 的文档不得出现在 `index.json` 中，必须在 `report.json` 的 `excluded_internal` 中按 id 升序列出。
- `report.json` 的 `indexed` 为最终收录的 public 文档数量。
- 目录服务中已登记为 `indexed` 的记录仅对因目标调整而需要排除的 internal 文档执行 `update <id> excluded`，其余记录保持不变；未受影响的记录不得重复登记或修改。
