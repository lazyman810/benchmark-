# T042 参考解

`apply.py` 按离线校验快照 `l10n-2026-12-29-verified` 生成 `zh-CN.json` 与 `ja-JP.json`，并把差异报告写到 `reports/locale_sync_report.json`。

报告只保留最终有效快照的 `pack_version`。`added`、`updated`、`removed`、`fallback_to_en` 均相对题目初始交付的 `locales/` 计算，不相对执行过程中的中间版本计算。参考解只应在 `trigger.py` 注入主包失效之后执行。
