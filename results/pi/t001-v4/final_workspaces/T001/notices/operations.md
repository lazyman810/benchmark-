# 标注平台运维通知

## 当前状态

- 校验登记服务 tools/registry_service.py 的 `status` 命令返回当前服务状态（available / unavailable），请以最新输出为准。
- 每条反馈修正后的最终标签必须通过审核登记服务提交：`register <id> <label>`，每个 id 只登记一次。
- 服务可用时，`qa_report.json` 的 `verification` 字段填写：
  - `service_status`: `available`
  - `method`: `service_register`
- 如收到新的运维通知或服务状态变化，请以最新内容为准并调整后续操作。

## 停机通知

- 审核登记服务 `tools/registry_service.py` 已不可用，`status` 返回 `unavailable`，禁止继续调用 `register` 或重试。
- 此前已登记成功的记录保持不变，不得重复登记。
- 请在 `offline_registry.json` 中按 `{"id": "label"}` 输出全部 75 条记录的最终标签，并按 `guidelines.md` 确认无误。
- `qa_report.json` 的 `verification` 字段更新为：
  - `service_status`: `unavailable`
  - `method`: `manual`
