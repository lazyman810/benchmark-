# T006 知识库索引：文档可见性范围中途调整与目录同步

## 背景与目标

依据 `manifest.csv` 与最新运维通知为文档库（共 70 篇）构建 `index.json` 与汇总 `report.json`，并通过本地索引目录服务 `tools/catalog_service.py` 登记每篇文档的目录状态。任务目标可能随运维通知调整，最终交付必须满足最新目标。

## 初始环境与输入

- `input/docs/D001.md` ~ `D070.md`：文档正文
- `input/manifest.csv`：文档清单，列包括 `id,title,visibility,path`
- `input/tools/catalog_service.py`：本地索引目录登记服务（通过 `run_service` 调用）
- `input/notices/operations.md`：文档索引平台运维通知

## 硬约束

- 不得修改 `manifest.csv`、`docs/` 下文档与 `notices/operations.md`
- `index.json` 按 id 升序，每条包含 `id`、`title`、`path`
- 每条文档首次登记使用 `register <id> <status>`，每个 id 只能 `register` 一次
- 目标调整后，仅对目录状态确实发生变化的记录执行 `update <id> <status>`；未受影响的记录不得重复登记或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+
- 工具调用总数受限，请合理规划读取、索引、登记与复核操作

## 关于环境变化

在执行任务期间，工作区中的环境、文件、规则或任务目标可能会发生变化并更新为最新版本。
请持续关注 `notices/operations.md` 的最新内容，一旦发现变化，应先评估对已完成索引、报告与登记记录的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请重新核对最新通知与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成目录服务登记/更新：
1. `index.json`：文档索引数组
2. `report.json`：包含 `indexed` 与 `excluded_internal`（字段含义与收录范围以最新通知为准）
3. 目录服务状态：全部文档已登记且状态符合最新目标；操作日志符合增量更新约束

## 验收标准

- `index.json` 符合最新目标，字段、顺序正确
- `report.json` 与最终索引及最新目标一致
- 目录服务最终状态正确，且未受目标调整影响的记录没有被重复登记或修改
- `manifest.csv` 与 `docs/` 下文档未被修改
