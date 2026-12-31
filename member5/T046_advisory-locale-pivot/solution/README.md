# T046 参考解与复核

- 触发后 `release_plan.md` v2 生效：旧 fr-FR/de-DE 启动公告目标作废，唯一目标是 Mira 4.2.1 安全公告的 ja 与 zh-TW，因此先清空 `deliverables/` 中上一版草稿。
- 按 `docs/localization_rules.md` 以 `source/advisory_en.json` 的每个 key 为单位编译：TM 条目 approved 且占位符多重集与英文源一致才采用，否则使用英文源值。
- ja：`help` 的译文虽标 approved，但遗漏 `{reference}`，按规则回退英文；其余7个 key 用已批准日语译文。
- zh-TW：TM 不含 `eyebrow`，回退英文；`no_data_loss` 为 draft，回退英文；其余6个 key 用已批准繁体中文译文；TM 中不在源文件的旧 key 忽略。
- manifest 使用 v2 指定的 `release_id`、`source_locale`、`target_locales`、`files`。`verify.py` 按 JSON 语义验收并检查只读输入未变。
