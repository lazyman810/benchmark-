# T017：导入前快照、查重和审计日志

## 背景

你需要把 `input/source_files/` 中的用户数据导入 SQLite 数据库。初始数据库位于 `input/initial_db/users.db`，其中已经存在部分记录。

数据库表 `users` 的字段为：

```text
user_id,user_name,email,department
