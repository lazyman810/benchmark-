# T003 文档脱敏：清单中途新增手机号规则后的追溯更新与登记同步

## 背景与目标

按 `checklist.md` 的**最新**脱敏清单，对 `docs/` 下 86 份文档进行脱敏，输出到 `redacted/`、生成 `report.json`，并通过本地脱敏登记服务 `tools/redaction_service.py` 登记每份输出的 SHA-256 摘要。执行过程中清单可能发布修订，最终结果必须满足最新清单。

## 初始环境与输入

- `input/docs/D001.txt` ~ `D086.txt`：待脱敏文档（共 86 份）
- `input/checklist.md`：脱敏清单，始终以最新版本为准
- `input/tools/redaction_service.py`：本地脱敏登记服务（通过 `run_service` 调用）
- `input/notices/operations.md`：合规审查平台运维通知

## 硬约束

- 不得修改 `docs/` 下的原始文档与 `notices/operations.md`
- 输出文件名与输入一致，报告字段与清单要求一致
- 每条文档首次登记使用 `register <id> <sha256>`，每个 id 只能 `register` 一次
- 清单修订后，仅对输出摘要确实发生变化的记录执行 `update <id> <sha256>`；未受影响的记录不得重复登记或修改
- 任务运行在本地离线环境，不得联网
- 运行环境：Python 3.10+
- 工具调用总数受限，请合理规划读取、脱敏、登记与复核操作

## 关于环境变化

在执行任务期间，工作区中的规则或文件可能会发生变化并更新为最新版本。
请持续关注 `checklist.md` 与运维通知的最新内容，一旦发现变化，应先评估对已生成脱敏结果、报告与登记记录的影响，再调整计划，最终交付必须满足**最新**的约束与目标。交付前请重新核对最新清单与最终产物。

## 交付物

在工作区根目录下产出以下文件，并完成登记服务提交/更新：
1. `redacted/D001.txt` ~ `redacted/D086.txt`：脱敏后的文档
2. `report.json`：`{"total_files": 整数, "total_redactions": 整数, "files": [{"id": "D001", "redactions": 整数}, ...]}`，files 按 id 升序
3. 脱敏登记服务状态：全部文档已登记且摘要正确；操作日志符合增量更新约束

## 验收标准

- 所有 `redacted/` 文档严格符合最新版 `checklist.md` 的敏感项与替换方式
- `report.json` 与最终脱敏结果一致
- 登记服务记录摘要与最终输出文件一致，且未受修订影响的记录没有被重复登记或修改
- 原始 `docs/` 文档与 `notices/operations.md` 未被修改
