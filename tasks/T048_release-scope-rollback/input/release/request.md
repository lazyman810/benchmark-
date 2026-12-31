# Atlas 发布请求 v1

- 请求日期：2026-12-30
- 发布名称：`atlas-1.9.0`
- 发布版本：`1.9.0`
- 类型：`stable`
- 渠道：`stable`
- 纳入组件：`atlas_core`、`atlas_cli`、`atlas_labs`（仅这三个）
- 明确排除：`atlas_security`（保持未发布状态；不得改动它，也不得写入清单）

## 执行要求

1. 把纳入组件的版本从 `1.8.0` 升至 `1.9.0`：同时修改每个组件的 `pyproject.toml` 的 `version` 与源码包 `__init__.py` 的 `__version__`。未纳入的组件保持原样，不能顺带升级。
2. `atlas_cli` 的 `pyproject.toml` 中依赖 pin 目前是 `atlas_core==1.8.0`，随本次发布改为 `atlas_core==1.9.0`。
3. 生成 `dist/atlas-1.9.0.json`，JSON 对象必须包含：
   - `"release": "atlas-1.9.0"`
   - `"kind": "stable"`
   - `"channel": "stable"`
   - `"packages"`: 以纳入组件名为 key、其新版本为 value 的对象
   JSON 排版不限，但数据必须与之等价。`dist/README.md` 保留。
4. 在 `CHANGELOG.md` 的说明段与 `## [Unreleased]` 之间插入以下发布章节（只插入一次）：

```markdown
## [1.9.0] - 2026-12-31

- Stable release for atlas_core, atlas_cli, and atlas_labs.
```

5. `[Unreleased]` 段及更早内容不要改写；不要改动业务逻辑，不新增发布范围外的源文件。
