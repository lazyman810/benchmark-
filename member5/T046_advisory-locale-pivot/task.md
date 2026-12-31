# T046 安全公告抢占发布：本地化目标切换与旧产物清理

## 背景与目标

你是 Mira 产品的本地化发布工程师。工作区里有一份本地化发布计划、待发布的英文源文案、各语种翻译记忆以及上一轮留在 `deliverables/` 的发布草稿。你应依据**当前最新**的 `release_plan.md` 与 `notices/` 完成最终发布包，而不是机械延续已经作废的目标。

执行期间发布优先级、范围或验收口径可能随新通知更新。若旧计划被取代，你此前按旧目标产出的文件或半成品也要按最新目标处理；最终只交付当前要求的发布包。

## 初始材料

- `release_plan.md`：本地化发布计划；后续可能追加新版本
- `source/launch_en.json`、`source/advisory_en.json`：英文源文案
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

## 交付物

按最终生效的发布计划生成 `deliverables/` 下的目标语种 JSON 和 `deliverables/manifest.json`。各文件必须使用计划的 release id、语种集合、路径写法与编译规则。

## 验收标准

- `deliverables/` 最终文件集合与当前发布目标完全一致，旧目标的过期文件没有残留
- 每个目标语种文件只含对应英文源文案的全部 key，值与依据规则选用的文本一致：已批准且占位符与源一致的译文才可采用，否则回退到英文源文案
- manifest 的 release id、source locale、target locales 与 files 全部符合最新计划
- `source/`、`memory/`、`docs/` 等输入未被改写
