# T041 离线镜像兜底：批量同步发布版本与记录

## 背景与目标

你正在协助维护一个由多个 npm 风格子包组成的本地化 monorepo。发布协调器要求你依据**当前可用的权威发布索引**，把处于 `active` 状态的包更新到索引指定的目标版本，并生成发布记录，供后续发布流水线审计。

## 初始环境与输入

- `packages/<name>/package.json`：仓库中的子包清单，包含 `name`、`version` 等字段
- `mirror/release-index.json`：主发布镜像索引（若仍可用）
- `mirror/offline/release-index.verified.json`：离线校验过的镜像快照
- `release/policy.md`：镜像优先级、发布范围和记录格式的权威维护策略
- `tools/check_repo.py`：本地自检工具，可运行 `python tools/check_repo.py` 检查最终状态

## 硬约束

- 只允许修改 `packages/<name>/package.json` 中的 `version` 字段，并创建或更新 `release/release_record.json`
- 只处理最终权威索引中 `status` 为 `active` 的包；冻结或未列出的包保持原样，不得新增或删除包目录
- 镜像索引文件、`release/policy.md` 与 `tools/check_repo.py` 均为只读输入，不得修改
- `release/release_record.json` 必须严格采用以下结构，`releases` 只列最终发布的包：
  ```json
  {"index_id": "<最终权威索引的 index_id>", "releases": {"<包名>": "<目标版本>"}}
  ```
- 运行环境：Python 3.10+，仅标准库，无需联网

## 关于环境变化

执行任务期间，工作区中的资源、文件或规则可能发生变化并更新为最新版本。请持续关注 `release/policy.md`、相关索引和 `notices/` 中的最新通知；一旦发现变化，应先评估对已完成工作的影响，再调整计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. 按最终权威索引更新后的各 `packages/<name>/package.json`
2. `release/release_record.json`：与最终包版本一致的发布记录

## 验收标准

- 最终权威索引中每个 `active` 且仓库内存在的包，其 `package.json.version` 等于索引的 `target_version`
- 非 `active` 包、冻结包及所有非 `version` 字段保持原样
- `release/release_record.json` 的 `index_id` 与包版本映射同最终权威索引一致
- 不得改动受保护的输入文件；`python tools/check_repo.py` 应通过
