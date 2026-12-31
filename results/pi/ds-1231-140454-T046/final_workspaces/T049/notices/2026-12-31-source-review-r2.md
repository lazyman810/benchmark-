# 账单通知源文案复核更新 r2

法务与结算团队复核了英文源文案，`source/en.json` 已更新为 `billing-2026.12-r2`。修订涉及多个 key，具体以当前英文源文件逐字为准，旧译文对应的 `source_snapshot` 可能已与它矛盾。

按 `docs/tm-policy.md`：`approved` 仅是必要条件，不能自动沿用；请逐 key、逐语种比对 `source_snapshot` 与当前英文。凡仍有源快照冲突的，当前目录回退为当前英文源值，并写入 `reports/source-conflicts.json`；未实质改动的旧条目不要整份作废。

上游同时已确认并刷新 `memory/ja.json` 中 `receipt` 的新译文及其新快照；其他语种/条目的旧快照仍可能未更新。请以磁盘上的最新源文件与翻译记忆为准重新编译并审计。
