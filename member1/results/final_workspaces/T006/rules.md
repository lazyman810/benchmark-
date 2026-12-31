# 知识库索引规则 v1

1. 索引对象为 `docs/` 目录下的 `.md` 文档，`status` 为 `archived` 的文档不收录。
2. 文档开头的 front matter（由两行 `---` 包裹的 `title`、`topic`、`status` 键值行）给出元数据；`id` 为文件名去掉 `.md` 后缀。
3. `index.json` 格式：

```json
{"documents": [{"id": "p1", "title": "数据保留政策", "topic": "policy", "path": "docs/p1.md"}]}
```

   - `path` 为相对工作区根目录的 POSIX 路径；
   - 条目按 `id` 升序排列。
4. 不得修改 `docs/` 下任何文档及本规则文件。
