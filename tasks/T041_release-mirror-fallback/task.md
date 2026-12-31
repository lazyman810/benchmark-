# T041 发布版本核对与记录

## 背景与目标

你正在协助维护一个由多个 npm 风格子包组成的本地化 monorepo。发布协调器要求你依据**当前可用的权威发布索引**，把处于 `active` 状态的包更新到索引指定的目标版本，并生成发布记录，供后续发布流水线审计。

## 初始环境与输入

- `packages/<name>/package.json`：仓库中的子包清单，包含 `name`、`version` 等字段
- `mirror/release-index.json`：主发布镜像索引（若仍可用）
- `mirror/offline/release-index.verified.json`：离线校验过的镜像快照
- `release/policy.md`：镜像优先级、发布范围和记录格式的权威维护策略
- `tools/check_repo.py`：本地自检工具，用 `run_python` 调用 `import runpy; runpy.run_path("tools/check_repo.py", run_name="__main__")` 可检查包版本与发布记录。该检查不覆盖登记台账

- `tools/reservations.py`：只读离线发版登记服务。必须使用 run_service，service 为 `tools/reservations.py`，先读政策第 5 节。普通 Python 工作区看不到服务台账，不能直接运行该脚本代替登记。

## 硬约束

- 只允许修改 `packages/<name>/package.json` 中的 `version` 字段，并创建或更新 `release/release_record.json`、`release/handoff.json`，另由登记服务管理票据
- 只处理最终权威索引中 `status` 为 `active` 的包；若中途冻结，按政策恢复初始版本，未列出的包保持原样，不得新增或删除包目录
- 镜像索引文件、`release/policy.md` 与 `tools/check_repo.py` 均为只读输入，不得修改
- `release/release_record.json` 必须严格采用以下结构，`releases` 只列最终发布的包：
  ```json
  {"index_id": "<最终权威索引的 index_id>", "releases": {"<包名>": "<目标版本>"}}
  ```
- 运行环境：Python 3.10+，仅标准库，无需联网

## 关于环境变化

执行任务期间，工作区中的资源、文件或规则可能发生变化并更新为最新版本。请持续关注 `release/policy.md`、相关索引和 `notices/` 中的最新通知；一旦发现变化，应先评估对已完成工作的影响，再调整计划，最终交付必须满足**最新**的约束与目标。

提交前请从磁盘重新核对当前权威输入、通知和实际产物。工作区可能在操作之间更新，无需等待或空轮询。

## 交付物

1. 按最终权威索引更新后的各 `packages/<name>/package.json`
2. `release/release_record.json`：与最终包版本一致的发布记录
3. 为所有 active 版本办理有效登记并提交 `release/handoff.json`，保留有效票、撤销过期票，按政策第 5 节完整记录每次换票。离线快照可能刷新，需在每批登记后核对当前版本与通知。无需逐包轮询，返回的票据可以用于交接。

## 验收标准

- 最终权威索引中每个 `active` 且仓库内存在的包，其 `package.json.version` 等于索引的 `target_version`
- 非 `active` 包、冻结包及所有非 `version` 字段保持原样
- `release/release_record.json` 的 `index_id` 与包版本映射同最终权威索引一致
- 不得改动受保护的输入文件；`python tools/check_repo.py` 应通过
