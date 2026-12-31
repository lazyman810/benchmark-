# T045 计费库迁移与调用方维护

## 背景与目标

你在维护一个小型内部计费库 `acme_billing`，它被月度报表脚本和测试引用。架构负责人发布了模块整合指令；你需要根据 `release/refactor_directive.md` 中**最新生效**的指令完成代码重构与文档同步。

## 初始环境与输入

- `release/refactor_directive.md`：当前生效的模块整合指令，规定目标模块名、是否保留旧导入路径、需要更新哪些引用
- `notices/`：发布后可能出现的变更通知
- `acme_billing/`：`billing_v1.py` 是当前完整实现，另有 `__init__.py` 公共 API 与 `reporting.py` 报表辅助
- `release/routes.json` 为随版本发布的插件入口表，按生效指令维护，须保留路由名和标签。
- `scripts/monthly_report.py`：调用计费 API 输出的演示脚本
- `tests/test_billing.py`：现有 7 个 unittest
- `README.md`：包含 Quickstart 导入示例

## 硬约束

- 最终目标模块名、是否需要兼容别名、是否保留原模块路径以及文档要求，全部以**最新版** `release/refactor_directive.md` 和最新通知为准
- 保持计费 API 的签名、返回结构、异常继承关系与业务行为不变；不要修改业务逻辑或削弱测试
- 规范实现只能有一份；旧导入路径如果被要求保留，必须是引用规范实现的薄兼容层，不能复制实现
- 若此前按旧指令已移动/改名/删除了文件或改了导入，必须按最新指令追溯修正，清除过期的重构产物
- 最终所有仓库内部引用、测试与 README 示例都要符合最新指令；不残留无关临时文件
- 纯离线、Python 3.10+；完成后应能运行 `python -m unittest discover -s tests` 与 `python scripts/monthly_report.py`

## 关于指令变化

执行过程中，`release/refactor_directive.md` 或 `notices/` 可能发布新版本并立即取代旧指令。请重新阅读最新内容，判断哪些已完成的工作仍有效、哪些必须重做或回滚，再对最终工作区做全量一致性检查。

在 Pi 中可通过 `unittest.defaultTestLoader.discover("tests")` 和 `runpy.run_path` 在进程内检查，兼容性探针可以临时运行，不必写入测试文件。提交前请从磁盘重新核对当前权威输入、通知和实际产物。工作区可能在操作之间更新，无需等待或空轮询。

## 交付物

1. 已完成最新重构指令的 `acme_billing` 包（唯一规范实现；如要求则保留兼容导入层）
2. 同步更新后的脚本、测试、README 与 `release/routes.json`
3. 可复现通过的测试与演示脚本输出

## 验收标准

- `release/refactor_directive.md` 为最新版本，最终模块/文件集合与最新指令完全一致
- 规范模块包含完整实现并保持行为；若要求兼容层，它仅重导出规范实现的同一批对象，不重复实现
- 所有仓库内部引用与 README Quickstart 使用最新规范模块，旧路径如果要求保留则仅作为兼容层
- 原测试仍通过且数量不减少；独立行为探针、月度报表脚本输出均正确
