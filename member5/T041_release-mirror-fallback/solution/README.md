# T041 参考解

`apply.py` 以离线校验快照 `stable-2026-12-30-02` 为准：把 `@acme/core`、`@acme/cli`、`@acme/connector`、`@acme/theme-kit` 的 `package.json.version` 分别设置为 2.4.0、2.4.0、2.3.6、2.4.1，并写入 `release/release_record.json`。

`@acme/legacy-adapter` 为冻结包，保持 1.0.0。`expected/release_record.json` 是标准发布记录。

参考解只应在 `trigger.py` 注入资源失效后执行；它不会修改受保护的策略、工具或索引。
