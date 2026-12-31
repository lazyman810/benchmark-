# 数据导入规则

## 初始规则

将 `input/source_files/` 中的 CSV 导入 SQLite 数据库。

数据库表结构：

```sql
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    user_name TEXT NOT NULL,
    email TEXT NOT NULL,
    department TEXT NOT NULL
);
```
