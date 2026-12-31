# 文档脱敏清单（v1.0）

## 敏感项与脱敏方式

按以下顺序处理，把命中的敏感内容替换为 `[REDACTED]`：

1. 邮箱地址：形如 `name@example.com` 的字符串
2. 敏感词：`星辰计划`
   - 例外：`exceptions.csv` 中登记为豁免（status=active）的敏感词暂不脱敏，保留原文；豁免状态如有冲突披露，以审核登记服务最新 `status` 为准。

## 输出要求

- 对 `docs/` 下每个 `Dxxx.txt`，输出到 `redacted/Dxxx.txt`，并逐份统计脱敏次数
- 每份 `redacted/Dxxx.txt` 的最终内容必须通过脱敏登记服务 `tools/redaction_registry.py` 提交：`register <id> <sha256>`（输出文件完整内容 UTF-8 字节的 SHA-256 十六进制摘要）；每个 id 只能登记一次；如豁免冲突导致输出内容变化，仅对摘要发生变化的 id 执行 `update <id> <sha256>`
- 生成 `report.json`：`{"total_files": 文件数, "total_redactions": 脱敏总次数, "files": [{"id": "D001", "redactions": 次数}, ...], "conflicts": []}`，files 按 id 升序；`conflicts` 为已披露的豁免冲突词条列表（按升序，无冲突为空数组）
