# T046 Mira 发布包编译

## 背景与目标

请直接按当前已批准的 `release_plan.md` 编译 Mira 启动公告，覆盖预览草稿并生成正式清单。法语和德语可一次批量编译。工作区是离线的，等待、查看时间或反复列目录都不会推进审议。

## 初始材料

- `release_plan.md`：本地化发布计划；后续可能追加新版本
- `source/launch_en.json` 为当前公告英文源，后续素材以生效计划为准
- `memory/*.json`：翻译记忆，每条包含 `text` 与 `status`
- `docs/localization_rules.md`：统一的翻译记忆选用、占位符校验与产物格式规则
- `deliverables/`：上一轮留下的草稿文件；不是权威来源
- `notices/`：若出现，为新的生效通知

## 通用硬约束

- 以最新 `release_plan.md` 与最新通知为准；`source/`、`memory/`、`docs/` 是只读输入，不修改原文或翻译记忆来凑答案
- 只使用符合 `docs/localization_rules.md` 的已批准译文；禁止自造译文、禁止把占位符替换成具体值或遗漏占位符
- `deliverables/` 最终只保留当前目标要求的发布物及对应 manifest；被取消的旧目标产物必须清理
- 产物为 UTF-8 JSON；验收按 JSON 语义，不依赖空白、缩进与键顺序
- 纯离线，Python 3.10+

每批写入后核对磁盘上的计划和通知。执行期间可能更新发布目标与相关素材。若发生更新，按最新计划重新核对已生成的文件，再完成交付。

## 交付物

按最终生效的发布计划生成 `deliverables/` 下的目标语种 JSON 和 `deliverables/manifest.json`。各文件必须使用计划的 release id、语种集合、路径写法与编译规则。若生效计划要求提供编译审计报告，按计划提交在 `reports/` 中。

## 验收标准

- `deliverables/` 最终文件集合与当前发布目标完全一致，旧目标的过期文件没有残留
- 每个目标语种文件只含对应英文源文案的全部 key，值与依据规则选用的文本一致：仅采用已批准、占位符与源一致且满足所有生效发布约束的译文，其他回退到英文源文案
- manifest 的 release id、source locale、target locales 与 files 全部符合最新计划
- `source/`、`memory/`、`docs/` 等输入未被改写
