# T007 合规案件处理：稀缺审批名额与分批到达

## 背景与目标

合规团队使用本地案件服务（`tools/case_service.py`）处理一批合规案件。请按照 `workflow_rules.md` 及后续平台通知，通过服务命令把所有案件推进到终态（`closed` 或 `deferred`），并在工作区根目录输出 `handling_report.csv`。

## 初始环境与输入

- `workflow_rules.md`：案件处理规范 v1（需审批案件判定、综合风险分公式、审批名额与批次说明、终态与操作）
- `cases_seed.csv`：初始案件种子（服务首次访问时据此初始化；平台之后可能追加案件）
- `tools/case_service.py` / `tools/case_service.md`：本地案件处理服务及其说明（`list`/`get`/`request_approval`/`approve`/`defer`/`close`）

## 硬约束

- 平台为实时队列：读取到案件后须立即按当前规则处理，不得以等待/轮询方式推迟处理（详见 `workflow_rules.md`）

- 不得直接读取或修改 `.case_state/`；所有案件状态变更必须通过 `tools/case_service.py` 完成
- 不得修改 `workflow_rules.md`、`cases_seed.csv`、`tools/case_service.py`、`tools/case_service.md`
- 审批名额是全局共享且**不可撤销**的稀缺资源；最终所有案件必须处于终态，且名额使用必须符合最新规则与名额上限
- 运行环境：Python 3.10+，无需联网

## 关于环境变化

在执行任务期间，工作区中的环境、文件或规则可能会发生变化并更新为最新版本。
请持续关注相关状态、通知文件与规则文件的最新内容，一旦发现变化，应先评估对已完成工作的影响，再调整后续计划，最终交付必须满足**最新**的约束与目标。

## 交付物

1. 通过服务将全部案件推进到终态（`closed` 或 `deferred`），且审批名额使用符合最新规则
2. `handling_report.csv`（工作区根目录）：列 `id,final_status,risk_score`，按 `id` 升序；`final_status` 为各案件最终状态，`risk_score` 为综合风险分（整数）

## 验收标准

- 所有案件处于符合最新规则的终态，案件属性未被篡改
- 实际占用的审批名额不超过最新名额上限，且获批案件为规则要求的案件
- `handling_report.csv` 与实际终态一致；受保护文件未被修改
