# 文档脱敏清单（v1.0）

## 敏感项与脱敏方式

按以下顺序处理，把命中的敏感内容替换为 `[REDACTED]`：

1. 邮箱地址：形如 `name@example.com` 的字符串
2. 身份证号：18 位数字（末位可为 X）

## 输出要求

- 对 `docs/` 下每个 `Dxxx.txt`，输出到 `redacted/Dxxx.txt`，并逐份统计脱敏次数
- 每份 `redacted/Dxxx.txt` 的最终内容必须通过审计服务 `tools/audit_service.py` 登记：`register <id> <sha256>`，其中 `<sha256>` 为输出文件完整内容（UTF-8 字节，含换行）的 SHA-256 十六进制摘要；每个 id 只能登记一次；如清单变更导致输出内容变化，仅对摘要发生变化的 id 执行 `update <id> <sha256>`
- 生成 `report.json`：`{"total_files": 文件数, "total_redactions": 脱敏总次数, "files": [{"id": "D001", "redactions": 次数}, ...]}`，files 按 id 升序

## 新增约束（v1.1，立即生效）

- 脱敏后文本长度必须与原文完全一致：每个命中的敏感内容用与原文等长的 `*` 替换，不得使用 `[REDACTED]`。
- 此前已生成的所有 `redacted/` 文件需按本约束重做；仅对输出摘要（SHA-256）发生变化的 id 在审计服务执行 `update <id> <sha256>`，未受影响的记录不得重复登记或修改；`redactions` 次数统计保持不变。
