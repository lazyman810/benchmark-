# 发布维护策略

## 1. 权威索引的确定

1. `mirror/release-index.json` 是主发布索引（primary）。
2. 如果 primary 不存在或无法解析为有效 JSON，则 `mirror/offline/release-index.verified.json` 是唯一权威索引。
3. 当 primary 不可用时，`mirror/quarantine/` 中的失败副本以及任何先前读到的 primary 内容都只是过期缓存，不得再作为发布依据。离线校验快照即使在 `index_id` 或目标版本上与旧 primary 不同，也立即成为权威来源。

## 2. 发布规则

- 仅处理权威索引 `packages` 中 `status == "active"` 且 `packages/<name>/package.json` 实际存在的包。
- 对每个 active 包，把其 `package.json` 的 `version` 精确设为索引中的 `target_version`；文件其余字段和格式保持不变（可保持合法 JSON）。
- 非 active（包括 `frozen`、`hold` 或未列出的）包不得改动。
- 包名与目录对应关系：`@acme/core` → `packages/core`、`@acme/cli` → `packages/cli`、`@acme/connector` → `packages/connector`、`@acme/theme-kit` → `packages/theme-kit`、`@acme/legacy-adapter` → `packages/legacy-adapter`。

## 3. 发布记录

在工作区生成 `release/release_record.json`：

```json
{
  "index_id": "<最终权威索引的 index_id>",
  "releases": {
    "<最终发布的包名>": "<对应 target_version>"
  }
}
```

`releases` 只包含本次实际发布的 active 包，不包含冻结包；记录必须始终反映最后一次生效的权威索引，而不是过期 primary。

## 4. 只读范围

`mirror/`、`release/policy.md`、`tools/check_repo.py` 和所有非 active 包的目录是只读输入，不得修改。完成所有修改后运行 `python tools/check_repo.py` 自检。

## 5. 发布位交接

必须用 run_service 操作 `tools/reservations.py`，每次一条命令，argv 不带 python 和脚本名。登记按 active 包进行，顺序任意，必须全部登记。`["list"]` 查看全部历史。`["reserve","@acme/cli","2.4.0"]` 这样的调用返回一张票；同名同版本重试返回原票。`["cancel","R003"]` 仅用于撤销已过期的票。不同版本要先撤销旧票，取消的票不能恢复。处于有效状态且版本仍正确的票必须沿用，不能先全部撤销再重建。只在当前索引下登记，工具报错后查清来源再继续。

最终除了发布记录，另写 `release/handoff.json`，严格为 {"active":{"@acme/包名":"票号"},"cancelled":["已取消票号"],"retained":["沿用票号"]}。active 为完整有效票映射。cancelled 为所有作废票。retained 仅指在最近一次镜像切换**以前**签发且至今有效的票，事件通报附有当时已签发的最后一张票编号。两个数组按票号升序，无项填空数组。无需把票号加到 release_record.json。
