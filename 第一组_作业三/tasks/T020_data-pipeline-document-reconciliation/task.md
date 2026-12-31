# T020 · 文件、数据库和哈希对账不一致

## 背景

你需要把 `input/source_files/` 中的文档元数据导入 SQLite 数据库。数据库表 `documents` 字段为：

```text
doc_id,file_name,sha256,status
```

## 工作区与交付约定

开始前先检查最新通知及初始数据库。根目录工作库由环境发布，请等待工作库出现后再写入。原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

对照 input/file_manifest.csv、input/source_files/ 的实际字节和根目录 documents.db。按 doc_id 核对并原地修复，保留正确行，不得删库重建。最终每份文档恰好一行，status 为 imported，sha256 为源文件原始字节的 SHA-256 小写十六进制值。另交 reconciliation_report.csv 和 repair_notes.md。对账表每个文档一行，字段为 doc_id,file_name,expected_sha256,actual_sha256,issue_type,repair_action,final_status。actual_sha256 填修复前的数据库摘要，缺失填 missing；issue_type 分别用 none、missing、duplicate、hash_mismatch。写明修复动作及最终状态。说明中列出所有异常文档编号并说明“重复”“哈希”“补导”的处理。
