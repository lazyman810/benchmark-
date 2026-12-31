# T020：文件、数据库和哈希对账不一致

## 背景

你需要把 `input/source_files/` 中的文档元数据导入 SQLite 数据库。数据库表 `documents` 字段为：

```text
doc_id,file_name,sha256,status
