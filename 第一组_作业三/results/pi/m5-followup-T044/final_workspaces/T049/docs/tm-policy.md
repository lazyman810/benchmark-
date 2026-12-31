# Mira 翻译记忆与源修订冲突处理规范

## 1. 有效译文的判定

对当前 `source/en.json` 中 `strings` 的每个 key，按语种查看 `memory/<locale>.json` 的同名条目。该条目可被采用必须**同时**满足：

1. `status` 严格等于 `"approved"`；
2. `source_snapshot` 是字符串，且与当前英文字符串**逐字符完全相等**（包括大小写、数字、标点、占位符）；
3. `text` 是非空字符串，且其中命名占位符（形如 `{amount}`、`{effective_date}` 的 ASCII 标识符）的名称与出现次数，与当前英文源值的占位符多重集完全一致。

只要有一项不满足，就**不能采用这条 TM 译文**，该 key 必须回退为当前英文源字符串。不得自行改写旧译文或补造新译。

`source_revision` 是译文来源的溯源标签，只用于报告与排查，不是整份记忆失效的开关。源文件全局版本号变化后，仍要逐 key 比较 `source_snapshot` 与当前英文源；快照未变且状态 approved 的旧条目可继续采用。

## 2. 冲突的定义与审计报告

对每个目标语种，若 TM 中存在该 key 的条目，且其 `source_snapshot` 与当前英文源值**不相等**，就记为一条源快照冲突。冲突条目会在最终目录中回退为当前英文值；缺失条目或仅状态/占位符不合格但快照仍相等的，不在源快照冲突报告中列出（但仍须按第 1 节回退）。

最终写 `reports/source-conflicts.json`，必须是如下结构：

```json
{
  "source_revision": "<当前 source/en.json 的 revision 字段>",
  "by_locale": {
    "de": ["<该语种存在快照冲突的 key>", "..."],
    "ja": ["<同上>", "..."]
  }
}
```

- `by_locale` 必须且只能有目标语种 `de`、`ja` 两个键；
- 每个列表只列该语种真实存在快照冲突的 key，使用 key 的字典序升序排列，不得重复；
- 没有冲突的语种写空数组；不得漏报，也不得把未改动的句子误报为冲突；
- 报告的 `source_revision` 必须是当前源文件的版本。

## 3. 输出与只读约定

- `deliverables/de.json`、`deliverables/ja.json` 都是扁平的 `key -> string` 对象，key 集合恰等于当前 `source/en.json` 的 `strings`；JSON 缩进、键顺序不限，按语义验收。
- 不得为了通过验收修改 `source/`、`memory/`、`docs/` 中由任务环境提供并已更新的文件；不要删除或篡改上游通知。
- 生成后自检：每个目录只含当前源的 key；回退条目的值就是当前英文源；报告中各语种冲突与目录回退一致。

## 3. 翻译审核台的撤销与复核

交付时还要读取只读的 `qa/decisions.json`，并检查 `qa/amendments.json` 是否存在。两份文件如同时存在，合并成一条以整数 seq 排序的事件流。物理顺序与文件名均不代表先后。输出目录采用条目须同时通过第 1 节和本节。

- accept 或 reject 针对 (locale,key)，以最大 seq 的有效决定为准。没有有效决定时沿用第 1 节。reject 强制回退为当前英文，accept 不得覆盖快照、状态或占位符问题。第 2 节冲突只按源快照判定，不因人工决定变化。
- retract 撤销 target 指定的较早事件，可以撤销另一条撤销。最终一条事件有效当且仅当不存在指向它的有效撤销。多条撤销指向相同事件时只要还有一条有效，该事件就无效。已被撤销的 retract 不再对目标产生影响。
- 另交 `reports/decision-audit.json`，恰为 {"inactive":[失效的整数序号],"winners":{"de":{"键":胜出的决定序号},"ja":{...}},"blocked":{"de":["键"],"ja":[]}}。inactive 包含所有无效事件（含无效撤销），整数升序。winners 只列仍有有效决定的键，包含 accept 和 reject，包括原本就有快照冲突的条目。blocked 只列本来能通过第 1 节、仅因最终有效 reject 被迫改为英文的键，去重并按字典序升序。
