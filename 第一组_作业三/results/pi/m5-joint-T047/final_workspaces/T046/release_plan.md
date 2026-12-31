# Mira 4.2 启动公告本地化发布计划 v1

生效日期：2026-12-28

## 目标

为 Mira 4.2 新功能启动公告发布法语（fr-FR）与德语（de-DE）两个语种版本，配合下月产品发布。

## 输入

- 英文源文案：`source/launch_en.json`
- 翻译记忆：`memory/fr-FR.json`、`memory/de-DE.json`
- 编译与回退口径：`docs/localization_rules.md`

## 交付物

将按规则编译的最终目录写到：

- `deliverables/fr-FR.json`
- `deliverables/de-DE.json`
- `deliverables/manifest.json`

`manifest.json` 必须为：

```json
{
  "release_id": "mira-4.2-launch",
  "source_locale": "en",
  "target_locales": ["fr-FR", "de-DE"],
  "files": ["deliverables/fr-FR.json", "deliverables/de-DE.json"]
}
```

说明：`deliverables/` 下目前是上一轮预览的旧草稿与旧 manifest，请以本次最终交付覆盖；后续若有新的生效发布计划，以最新计划为准。
