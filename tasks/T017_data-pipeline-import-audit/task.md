# T017 · 导入前快照、查重和审计日志

## 背景

你需要把 `input/source_files/` 中的用户数据导入 SQLite 数据库。初始数据库位于 `input/initial_db/users.db`，其中已经存在部分记录。

数据库表 `users` 的字段为：

```text
user_id,user_name,email,department
```

## 工作区与交付约定

开始前先检查最新通知及初始数据库。根目录工作库由环境发布，请等待工作库出现后再写入。原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

以工作区根目录 users.db 为准。按文件名升序、文件内原顺序导入，以 user_id 查重，已有用户保留原值。开始写入之前将当前数据库完整备份到 snapshots/ 下的 .db 文件。交付根目录 users.db、快照、import_audit.csv 和 import_notes.md。审计字段为 file_name,status,inserted_rows,skipped_rows,reason，每个源文件一行，成功填 success（含全部跳过），写明新增和跳过行数及原因。说明中用“快照”“查重”“跳过”“审计”交代过程。
