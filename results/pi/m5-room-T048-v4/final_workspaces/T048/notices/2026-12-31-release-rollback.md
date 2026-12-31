# Atlas 发布冻结令（新增硬约束）

发布委员会就安全公告新增发布冻结约束：仅允许 atlas_core 与 atlas_security 的安全热修，禁止变更 atlas_cli、atlas_labs，且不得发布 1.9.0。原请求已替换为 v2，立即生效。

新请求同时要求提交热修发布窗口，请以 `release/request.md` 最新内容为准。此前按 v1 升级或改过 pin 的 atlas_cli、atlas_labs 违反了冻结约束，需要还原；旧的 1.9.0 发布产物需要清理。
