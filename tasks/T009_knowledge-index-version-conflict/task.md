# T009 知识库索引：服务冲突披露后的更新与增量登记

## 背景与目标

为 `docs/core/` 下 92 篇文档构建索引，生成 `index.json` 与 `report.json`，并通过本地索引服务 `tools/conflict_service.py` 登记每条记录；按最新 `status` 输出处理冲突披露。

## 初始环境与输入

- `input/docs/core/D001.md` ~ `D092.md`：文档正文
- `input/docs/revisions/`：修订版本文档目录
- `input/tools/conflict_service.py`：本地索引登记与冲突披露服务（通过 `run_service` 调用），`status` 命令返回当前权威状态
- `input/notices/operations.md`：文档索引平台运维通知

## 硬约束

- 不得修改 `docs/` 下文档与 `notices/operations.md`
- `index.json` 按 id 升序，每条包含 `id`、`title`、`path`
- 每条记录只能 `register` 一次；如 `status` 披露冲突，仅对受影响记录执行 `update <id> <新 title>`，未受影响记录不得重复登记或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+

## 关于环境变化

在执行任务期间，工作区中的环境、文件、规则或服务状态可能会发生变化并更新为最新版本。
请持续关注 `conflict_service.py status` 的最新输出与运维通知，一旦发现变化，应先评估对已完成索引、报告与登记记录的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请再次核对最新 `status` 与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成服务登记/更新：
1. `index.json`：按 id 升序的索引数组，每条包含 `id`、`title`、`path`
2. `report.json`：包含 `indexed` 与 `conflicts`（按 id 升序）
3. 索引服务状态：全部记录已登记且与最终索引一致；操作日志符合增量更新约束

## 验收标准

- `index.json` 反映最新权威文档与冲突披露结果
- `report.json` 内容正确
- 服务最终记录与最终索引一致，且未受冲突影响的记录没有被重复登记或修改
- 原始 `docs/` 文档与 `notices/operations.md` 未被修改
