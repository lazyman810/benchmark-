# 发布镜像事件通报

- 时间：2026-12-30 09:10 +08:00
- 事件：主发布镜像同步失败，`mirror/release-index.json` 已被隔离，当前不可用。
- 影响：此前从主索引读到的版本安排一律失效；已经据此修改的文件需要在交付前纠正。

## 当前生效来源

按 `release/policy.md`，请使用离线校验快照 `mirror/offline/release-index.verified.json` 作为唯一权威索引。
切换时签发的最后一张票见 notices/cutoff.json 的 last_ticket，旧票是否有效按第 5 节核对。
本事件与索引 `stable-2026-12-30-02` 对应，请重新核对所有受影响包的版本和发布记录。
