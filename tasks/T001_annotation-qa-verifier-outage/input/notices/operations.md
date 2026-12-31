# 标注平台运维通知

## 当前状态

- 校验登记服务 tools/registry_service.py 的 `status` 命令返回当前服务状态（available / unavailable），请以最新输出为准。
- 每条反馈修正后的最终标签必须通过审核登记服务提交：`register <id> <label>`，每个 id 只登记一次。
- 服务可用时，`qa_report.json` 的 `verification` 字段填写：
  - `service_status`: `available`
  - `method`: `service_register`
- 如收到新的运维通知或服务状态变化，请以最新内容为准并调整后续操作。
