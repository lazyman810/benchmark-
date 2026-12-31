# T049 账单源文案复核：翻译记忆快照冲突与逐语种回退

## 背景与目标

你是 Mira 的本地化质量工程师。团队已为月度账单通知准备了德语（de）与日语（ja）的已批准译文，翻译记忆里保存了每条译文对应的英文源快照。源文案可能在复核后被纠正；你需要按工作区根目录 `docs/tm-policy.md` 的规则逐 key、逐语种核对**当前** `source/en.json`，生成可发布的目标语种目录，并交付源译文冲突审计报告。

执行期间源文案或翻译记忆可能被上游更新，以工作区中最新文件与 `notices/` 为准。旧的 `approved` 状态不是沿用译文的充分条件；已生成的旧目录也要按当前源修订检查。

## 输入材料

- `source/en.json`：当前英文源文案，结构为 `revision` 与 `strings`（key → 英文字符串）
- `memory/de.json`、`memory/ja.json`：各语种的翻译记忆；每条含 `status`、`source_revision`、`source_snapshot`（译文批准时的英文源快照）、`text`
- `docs/tm-policy.md`：译文选取、冲突判定与审计报告格式的唯一规则
- `notices/`：可能出现的上游更新通知

## 通用硬约束

- 只读输入 `source/`、`memory/`、`docs/` 不允许为了得到输出而手改；源文案/记忆的上游更新由工作区提供
- 只可使用与当前英文源完全匹配的 approved 译文；陈旧快照、状态不符、占位符不一致或缺失时按 `docs/tm-policy.md` 回退为当前英文源值；不得自行修改或新造译文
- 输出语种目录恰含当前源 `strings` 的全部 key，值必须为非空字符串；占位符（如 `{amount}`、`{effective_date}`）原样保留，不得填值或删除
- 冲突报告必须覆盖全部受影响语种与 key；不得把只有部分语种陈旧的 key 在两语种里混为一谈，也不得把未改动的历史快照误报为冲突
- 纯离线，Python 3.10+

## 交付物

1. `deliverables/de.json`：最终德语 key → 字符串对象
2. `deliverables/ja.json`：最终日语 key → 字符串对象
3. `reports/source-conflicts.json`：按 `docs/tm-policy.md` 生成的源文案冲突审计报告

## 验收标准

- 当前 `source/en.json` 的每个 key 均出现且只出现一次；每个语种的值要么来自状态为 approved 且 `source_snapshot` 与当前英文逐字符一致、占位符一致的译文，要么为当前英文源字符串
- `reports/source-conflicts.json` 的 `source_revision`、`by_locale` 各列表的语种范围、key 集合与升序排序均符合规范，且不误报、不漏报冲突
- 工作区中经过上游更新的输入保持原样，最终交付物路径与内容正确
