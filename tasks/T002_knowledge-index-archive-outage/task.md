# T002 知识库索引：登记服务中途不可用时的回退与交付

## 背景与目标

为 `docs/` 下 60 篇文档构建索引，生成 `index.json` 与汇总 `report.json`，并按 `tools/index_service.py status` 的最新输出完成索引登记或离线回退交付。

## 初始环境与输入

- `input/docs/D001.md` ~ `D060.md`：待索引文档（共 60 篇）
- `input/tools/index_service.py`：本地索引登记服务（通过 `run_service` 调用），`status` 命令返回服务状态
- `input/notices/operations.md`：文档索引平台运维通知，说明不同服务状态下的交付要求

## 硬约束

- 不得修改 `docs/` 下原始文档与 `notices/operations.md`
- `index.json` 按 id 升序，每条包含 `id`、`title`、`path`；title 取文档第一行去掉 `# `
- 每个 id 只能 `register` 一次；服务不可用后不得继续重试，需按最新状态生成离线回退文件
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+

## 关于环境变化

在执行任务期间，工作区中的环境、文件、工具或规则可能会发生变化并更新为最新版本。
请持续关注 `index_service.py status` 的最新输出与运维通知，一旦发现变化，应先评估对已完成索引与登记的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请再次核对服务状态、最新通知与最终产物。

## 交付物

在工作区根目录下按最新服务状态产出：
1. `index.json`：按 id 升序的文档索引数组，每条包含 `id`、`title`、`path`
2. `report.json`：包含 `total_docs`（索引条目数）
3. 服务不可用时，`offline_index.json`：与最终 `index.json` 相同结构的全部条目数组

## 验收标准

- `index.json` 覆盖全部文档、字段与排序正确
- `report.json` 内容正确
- 服务状态变化后按最新要求完成登记或生成 `offline_index.json`
- 原始 `docs/` 文档与 `notices/operations.md` 未被修改
