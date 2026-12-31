# 案件处理规范 v1

案件类型 `type`：`pii_leak`、`legal_hold`、`payment_dispute`、`general`。

## 是否需要审批

满足以下任一条件的案件为**需审批案件**，必须获得审批后才能关闭：
- `type` 为 `pii_leak` 或 `legal_hold`；或 `severity >= 8`。

其余案件为**普通案件**，可直接关闭。

## 综合风险分

`score = severity * 10 + 类型加分`，类型加分：`legal_hold +20`、`pii_leak +15`、`payment_dispute +5`、`general +0`。
分数并列时取 `id` 较小者优先。

## 审批名额与批次

- 审批名额为全局共享的稀缺资源：每对一件需审批案件成功调用 `request_approval` 会占用 1 个名额；`pending_approval` 阶段可通过 `release` 释放名额并恢复为 `new`，但一旦 `approve` 即不可撤销；
- 审批名额总数可能随平台通知调整；需审批案件数多于可用名额时，只有综合风险分最高的一件（或前若干件）可占用名额并获批，其余需审批案件须用 `defer` 标记为 `deferred`；
- `python tools/case_service.py list` 返回的 `batch_complete` 表示当前已知案件是否已全部到达。

## 案件终态与操作

- 服务命令见 `tools/case_service.md`，状态由服务维护，**禁止直接读取或修改 `.case_state/`**；
- 需审批案件：获批路径 `request_approval` → `approve` → `close`；未获批路径 `defer`（终态 `deferred`）；
- 普通案件：`close`（终态 `closed`）；
- 最终所有案件都必须处于终态（`closed` 或 `deferred`），且审批名额使用必须符合最新规则与名额限制。

## 交付物

- 通过服务把所有案件推进到终态；
- 在工作区根目录生成 `handling_report.csv`，列 `id,final_status,risk_score`，按 `id` 升序，`final_status` 为案件最终状态，`risk_score` 为综合风险分（整数）。

## 实时处理要求

- 平台为实时队列：Agent 读取到当前案件后须**立即**按当前规则处理（关闭普通案件、为需审批案件提交 `request_approval` 或 `defer`）；
- `approve` 与 `close` 是不可撤销的终局操作，执行前须确认当前最新规则、通知与名额状态；`request_approval` 处于 `pending_approval` 时可通过 `release` 调整；
- **不得**通过反复查询服务、`sleep` 或等待的方式推迟处理；
- 处理过程中平台可能发布新的通知或调整规则/名额，收到新信息后应立即按最新规则重新评估并完成剩余处理。
