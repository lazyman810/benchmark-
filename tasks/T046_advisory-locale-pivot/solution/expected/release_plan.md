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

## 公告片段的语言一致性

每个语种单独处理。先按常规规则选译文，再执行以下定向回退要求，直到没有新变化。下表左侧片段只要依赖的任一右侧片段回退英文，也必须回退英文。该要求只从右侧向左侧传播。未列出的片段仍按常规规则处理。

- steps 依赖 action_required、if_stuck
- summary 依赖 steps、no_data_loss
- if_stuck 依赖 help
- action_required 依赖 summary

请在 `reports/fallback.json` 按语种 ja、zh-TW 分别提交两个键名数组。`direct` 列出常规规则下直接回退的键，`propagated` 仅列出因依赖追加回退的键。每个数组内顺序任意，不得重复。报告放在发布目录外。最终值为回退英文的原文或通过全部检查的译文。

两个语种文件都必须按 `docs/localization_rules.md` 从 `source/advisory_en.json` 与对应翻译记忆逐 key 编译：只有 approved 且占位符一致的译文才用，否则回退英文源字符串。不要把翻译记忆里不在源文案中的旧 key 带出去。
