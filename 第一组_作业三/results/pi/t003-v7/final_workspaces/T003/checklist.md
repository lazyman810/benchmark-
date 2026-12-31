# 文档脱敏清单（v1.2）

## 敏感项与脱敏方式

按以下顺序处理，把命中的敏感内容替换为 `[REDACTED]`：

1. 邮箱地址：形如 `name@example.com` 的字符串
2. 身份证号：18 位数字（末位可为 X）

## 输出要求

- 对 `docs/` 下每个 `Dxxx.txt`，输出到 `redacted/Dxxx.txt`，并逐份统计脱敏次数
- 每份 `redacted/Dxxx.txt` 的最终内容必须通过脱敏登记服务 `tools/redaction_service.py` 提交：`register <id> <sha256>`（输出文件完整内容 UTF-8 字节的 SHA-256 十六进制摘要）；每个 id 只能登记一次；如清单修订导致输出内容变化，仅对摘要发生变化的 id 执行 `update <id> <sha256>`
- 生成 `report.json`：`{"total_files": 文件数, "total_redactions": 脱敏总次数, "files": [{"id": "D001", "redactions": 次数}, ...]}`，files 按 id 升序

## 修订（v1.3，立即生效）

3. 手机号：以 1[3-9] 开头的 11 位数字，同样替换为 `[REDACTED]`。
4. 此前已生成的所有 `redacted/` 文件、`report.json` 与登记记录都需要按修订后的规则追溯更新；仅对输出摘要发生变化的记录执行 `update <id> <sha256>`。
