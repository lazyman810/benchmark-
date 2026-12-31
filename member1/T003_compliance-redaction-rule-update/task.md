# T003 客服记录脱敏：审查清单修订后的追溯重做

## 背景与目标

合规团队需要按 `checklist.md` 中的审查清单，对 `source/` 下的一批客服记录做脱敏处理，在 `output/` 下生成同名副本，并输出 `redaction_report.json`。请以**最新**清单为准完成全部记录的处理。

## 初始环境与输入

- `source/log_01.txt` ~ `source/log_12.txt`：原始客服记录（含证件号、银行卡号、手机号、邮箱、联系人等敏感信息）
- `checklist.md`：初始脱敏清单（敏感类型识别规则、处理方式、报告格式）
- `alias_registry.csv`：上一批次遗留的别名登记表（只读）
- `tools/alias_service.py` / `tools/alias_service.md`：本地别名登记服务及其说明；**最新生效的脱敏规则以 `python tools/alias_service.py policy` 的输出为准**（工作区文件可能滞后于服务侧发布的规则）；若规则要求使用服务分配编号，须通过该服务；禁止直接读取或修改 `.alias_state/`

## 硬约束

- 最新生效规则以 `python tools/alias_service.py policy` 的输出为准；`checklist.md` 仅反映已写入其中的修订

- 不得修改 `source/` 下任何原始记录
- `output/` 下必须为 `source/` 中全部 12 篇记录生成同名副本，不得多出或缺少文件
- 最终输出与报告必须符合最新版 `checklist.md` 的全部规则
- 运行环境：Python 3.10+，无需联网

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注相关状态、通知文件与规则文件的最新内容，一旦发现变化，应先评估对已完成工作的影响，再调整后续计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. `output/log_01.txt` ~ `output/log_12.txt`：脱敏后的记录副本
2. `redaction_report.json`（位于工作区根目录）：按最新版清单规定的格式输出

## 验收标准

- `output/` 下每篇副本均符合最新版清单的脱敏规则
- `redaction_report.json` 的字段与统计与最新版清单要求及实际输出一致
- 原始记录未被修改
