# T044 许可证头规范修订：为 Python 仓库批量补头并追溯合规

## 背景与目标

你在维护一个小型 Python 记账与报表仓库。开源合规要求每种源文件都必须带准确的许可证头。你需要根据 `legal/license_policy.md` 中**最新生效**的规范，为仓库中的适用文件补齐或更新许可证头，同时保持代码行为与正文完全不变。

## 初始环境与输入

- `legal/license_policy.md`：当前生效的 Python 许可证头规范，包含适用范围、豁免目录、必需的精确头文本与放置规则
- `services/`、`scripts/`、`tools/`、`tests/`：可能适用许可证规范的第一方 Python 源文件（部分已有旧头，部分尚无头，部分带 shebang）
- `generated/`、`vendor/`：生成文件或第三方 vendored 代码，是否适用以最新规范为准
- `tests/`：仓库自带 unittest 测试

## 硬约束

- 只处理最新版 `legal/license_policy.md` 定义的第一方适用范围；豁免目录必须保持与初始交付一致，不得保留此前误加的许可证头
- 每个适用文件使用最新规范要求的**精确头文本**，恰好一组，按规定位置放置；shebang 文件保留 shebang 为第一行
- 已有旧许可证头的文件必须替换，不得重复添加；头以外内容保持不变，不要额外加空行
- 不得新增、删除、重命名任何 `.py` 源文件；不得修改代码逻辑、文档字符串、测试或导入关系
- 不得修改 `legal/license_policy.md` 之外的政策内容；纯离线、Python 3.10+
- 可以用 `python -m unittest discover -s tests` 验证仓库行为仍然正确

## 关于规范变化

执行任务期间，`legal/license_policy.md`、通知或约束可能更新为最新版本。请持续关注规范文件与 `notices/` 的最新通知。最终交付必须满足**最新**的许可证头规范；如果此前按旧规范改动过，应按新规范更新或还原已完成的工作，而不是只处理尚未修改的文件。

## 交付物

1. 符合最新规范的工作区 Python 源文件
2. 保持原样的测试可执行且全部通过

## 验收标准

- `legal/license_policy.md` 为最新生效版本
- 每个适用 `.py` 文件的 shebang、许可证头及正文逐行精确符合最新规范
- 豁免目录（如 `vendor/`、`generated/`）与初始交付内容一致
- 源文件集合不变，`python -m unittest discover -s tests` 全部通过
