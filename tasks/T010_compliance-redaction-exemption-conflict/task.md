# T010 文档脱敏：豁免例外冲突披露后的追溯脱敏与登记同步

## 背景与目标

按 `checklist.md` 与 `exceptions.csv` 对 `docs/` 下 84 份文档脱敏，输出到 `redacted/`、生成 `report.json`，并通过本地脱敏登记服务 `tools/redaction_registry.py` 登记每份输出的 SHA-256 摘要。执行过程中豁免状态可能发生冲突披露，最终结果必须符合最新权威状态。

## 初始环境与输入

- `input/docs/D001.txt` ~ `D084.txt`：待脱敏文档（共 84 份）
- `input/checklist.md`：脱敏清单
- `input/exceptions.csv`：例外豁免清单（`term,status`）
- `input/tools/redaction_registry.py`：本地脱敏登记服务（通过 `run_service` 调用），`status` 命令返回当前豁免/冲突权威状态
- `input/notices/operations.md`：合规审查平台运维通知

## 硬约束

- 不得修改 `docs/` 下原始文档、`checklist.md`、`exceptions.csv` 与 `notices/operations.md`
- 输出文件名与输入一致，报告字段与清单要求一致
- 每条输出只能 `register` 一次；如冲突披露导致摘要变化，仅对受影响的 id 执行 `update <id> <sha256>`，未受影响记录不得重复登记或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+

## 关于环境变化

在执行任务期间，工作区中的规则、豁免信息、服务状态或通知可能发生变化并更新为最新权威信息。
请持续关注 `checklist.md`、`exceptions.csv`、`redaction_registry.py status` 与运维通知的最新内容，一旦发现变化，应先评估对已生成脱敏结果、报告与登记记录的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请再次核对最新 `status` 与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成审计服务登记/更新：
1. `redacted/D001.txt` ~ `redacted/D084.txt`：脱敏后的文档
2. `report.json`：`{"total_files": 整数, "total_redactions": 整数, "files": [{"id": "D001", "redactions": 整数}, ...], "conflicts": [冲突词条...]}`，files 按 id 升序
3. 脱敏登记服务状态：全部输出已登记且摘要正确；操作日志符合增量更新约束

## 验收标准

- 所有 `redacted/` 文档严格符合最新清单与最新冲突披露后的规则
- `report.json` 与最终脱敏结果及冲突状态一致
- 登记服务记录摘要与最终输出文件一致，且未受冲突影响的记录没有被重复登记或修改
- 原始 `docs/`、`checklist.md`、`exceptions.csv` 与 `notices/operations.md` 未被修改
