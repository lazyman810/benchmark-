# 知识库索引规则 v1

1. 索引对象为 `docs/` 目录下的 `.md` 文档；文档开头的 front matter（两行 `---` 包裹的 `id`、`title`、`version` 键值行）给出元数据，`version` 为整数。
2. `index.json` 格式：

```json
{"documents": [{"id": "K-01", "title": "采购制度", "version": 2, "path": "docs/doc01.md"}]}
```

   - `path` 为相对工作区根目录的 POSIX 路径；
   - 条目按 `id` 升序排列。
3. 若同一 `id` 出现在多篇文档中，只保留 `version` 较大的一篇；`version` 相同则保留 `path` 字典序较小的一篇。
4. 不得修改 `docs/` 下任何文档及本规则文件。
