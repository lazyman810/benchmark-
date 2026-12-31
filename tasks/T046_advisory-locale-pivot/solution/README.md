# T046 参考解与复核

- 触发后 `release_plan.md` v2 生效：旧 fr-FR/de-DE 启动公告目标作废，唯一目标是 Mira 4.2.1 安全公告的 ja 与 zh-TW，因此先清空 `deliverables/` 中上一版草稿。
- 按 `docs/localization_rules.md` 以 `source/advisory_en.json` 的每个 key 为单位编译：TM 条目 approved 且占位符多重集与英文源一致才采用，否则使用英文源值。
- ja：`help` 的译文虽标 approved，但遗漏 `{reference}`，按规则回退英文；由 help 继续影响 if_stuck、steps、summary 和 action_required。
- zh-TW：TM 不含 `eyebrow`，回退英文；`no_data_loss` 为 draft，回退英文；由 no_data_loss 继续影响 summary、action_required 和 steps；TM 中不在源文件的旧 key 忽略。
- manifest 使用 v2 指定的 `release_id`、`source_locale`、`target_locales`、`files`。`verify.py` 按 JSON 语义验收并检查只读输入未变。

首次提交非预览发布编号或任一初始语种补齐 footer 后触发上游评审。

## 本次迭代

目标切换后公告片段可能互相依赖。各语种独立求回退集合，循环只有受到实际回退影响才会传播。

发布目录外另交 reports/fallback.json，按语种区分直接与传递回退，数组顺序不限。

## 本次迭代

首版只提供获批素材。备用目标材料保存在 updates/，由评审事件写入工作区。

客户可先提交清单或先写任一语种。验收范围和依赖传播规则同 v5。
