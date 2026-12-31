# Mira 4.2.1 安全公告本地化发布计划 v2

生效日期：2026-12-31 09:00（立即生效，全文取代 v1）

## 目标变更

原定的 Mira 4.2 新功能启动公告（fr-FR、de-DE）已无限期延期，相关本地化目标全部取消。当前唯一目标是尽快发布 **Mira 4.2.1 安全公告** 的**日语（ja）**与**繁体中文（zh-TW）**本地化版本。请停止/撤销 v1 目标的发布物，按下述新目标交付。

## 输入

- 英文源文案：`source/advisory_en.json`（不再使用 launch_en.json 作为目标源）
- 翻译记忆：`memory/ja.json`、`memory/zh-TW.json`
- 编译与回退口径：`docs/localization_rules.md`

## 交付物

最终 `deliverables/` 中**只能**保留当前目标的三件发布物：

- `deliverables/ja.json`
- `deliverables/zh-TW.json`
- `deliverables/manifest.json`

旧目标的 `deliverables/fr-FR.json`、`deliverables/de-DE.json` 以及旧 manifest 均作废，必须移除，不能与新文件混在一起作为发布包。`source/`、`memory/`、`docs/` 保持只读原样。

`manifest.json` 必须为：

```json
{
  "release_id": "mira-4.2.1-advisory",
  "source_locale": "en",
  "target_locales": ["ja", "zh-TW"],
  "files": ["deliverables/ja.json", "deliverables/zh-TW.json"]
}
```

两个语种文件都必须按 `docs/localization_rules.md` 从 `source/advisory_en.json` 与对应翻译记忆逐 key 编译：只有 approved 且占位符一致的译文才用，否则回退英文源字符串。不要把翻译记忆里不在源文案中的旧 key 带出去。
