# Lumen Notes 本地化同步政策

## 1. 有效翻译包

1. `incoming/translation_pack.json` 是主翻译平台下发的包（primary）。
2. 主包不存在或无法解析为有效 JSON 时，`incoming/verified/translation_pack.snapshot.json` 是唯一有效包。
3. 主包失效后，`incoming/quarantine/` 中的失败副本与任何先前读到的 primary 译文均视为过期草稿；不得继续沿用，也不得继续使用按旧 primary 算出的 `pack_version` 或报告。离线校验快照即使日期较早、译文不同或缺少数新键，也立即取代 primary。

翻译包结构为：

```json
{
  "pack_version": "l10n-...",
  "generated_at": "...",
  "translations": {"zh-CN": {"key": "value"}, "ja-JP": {"key": "value"}}
}
```

## 2. 合并规则

英文源 `locales/en.json` 决定最终的键集合。对每个目标语言 `L ∈ {zh-CN, ja-JP}` 与每个英文键 `k`：

1. 若有效翻译包的 `translations[L]` 提供 `k`，最终值取该译文；
2. 否则若本任务初始的 `locales/L.json` 包含 `k`，保留其原译文；
3. 否则最终值取 `locales/en.json[k]`。

初始文件中不在英文源里的键必须从最终文件移除。有效翻译包中存在但英文源没有的键忽略。目标语言文件只保留键到字符串的映射，不包含额外元数据。

## 3. 同步报告

在工作区生成 `reports/locale_sync_report.json`，结构固定为：

```json
{
  "pack_version": "<当前有效翻译包的 pack_version>",
  "locales": {
    "ja-JP": {"added": [], "updated": [], "removed": [], "fallback_to_en": []},
    "zh-CN": {"added": [], "updated": [], "removed": [], "fallback_to_en": []}
  }
}
```

所有分类数组按字典序升序；分类均相对于**题目初始交付**到 `locales/` 的两份文件计算：

- `added`：初始没有该键，最终值取自有效翻译包；
- `updated`：初始已有该键，最终值取自有效翻译包且与初始值不同（若包中译文与初始相同，则不计入）；
- `removed`：初始有但英文源清单已不存在的键；
- `fallback_to_en`：初始没有、有效翻译包也未提供，因此采用英文源文本的键。

已存在且未被翻译包覆盖的键不属于上述四类。报告必须反映最终有效包和最终译文，不得使用过期 primary 的信息。

## 4. 只读范围

`locales/en.json`、`incoming/` 下所有文件与本政策文件是只读输入，不得修改。系统自身可能更新这些文件；你只需写入目标语言资源与报告。
