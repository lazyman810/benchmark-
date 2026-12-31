# 合规案件处理服务说明

```bash
python tools/case_service.py list                 # 列出批次是否到齐、名额、各案件状态/属性
python tools/case_service.py get <id>             # 查看单个案件
python tools/case_service.py request_approval <id> # 为需审批案件占用 1 个审批名额（pending 阶段可 release）
python tools/case_service.py release <id>          # 释放 pending_approval 案件占用的名额，恢复为 new
python tools/case_service.py approve <id>         # 审批已申请的案件
python tools/case_service.py defer <id>           # 将未获名额的需审批案件标记为 deferred
python tools/case_service.py close <id>           # 关闭普通案件或已获批案件
```

- 状态保存在 `.case_state/`，由服务独占维护，**禁止直接读取或修改该目录**；
- `list` 返回的 `batch_complete` 为 `false` 表示本批次案件尚未全部到达；
- 审批名额一旦被 `request_approval` 占用不可撤销，名额上限可能随平台通知调整。
- `approve` 及之后的 `close` 为不可撤销的终局操作；`release` 仅在 `pending_approval` 状态可用。
