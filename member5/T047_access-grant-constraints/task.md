# T047 访问授权追加约束：权限时限、双人会签与承包商回避

## 背景与目标

你是本地访问授权台的轮班人员。队列中既有待审批申请，也有此前已生效的访问授权。你需要依据 `policy.md` 中**最新生效**的规则，使用工作区自带的 `access_cli.py` 推进申请、授予或拒绝访问，并确保最终授权记录与审计日志一致。

## 初始环境与输入

- `policy.md`：当前访问授权政策（含批准规则与 CLI 用法）；权威只读文件
- `directory.json`：用户状态、直属经理、`employment_type`（employee/contractor）、`security_reviewer` 标记与 `as_of` 日期；只读
- `requests.json`：7 条申请，其中 `AR-090` 为 historical granted、`AR-101`–`AR-105` 为 pending、`AR-106` 为 withdrawn；管理员字段不可修改
- `grants.json`：已有历史 active 授权；管理这些记录只能用 `access_cli.py`
- `access_cli.py`：离线状态机 CLI；`status` 可查看当前状态，`grant` / `deny` / `revoke` 会维护 JSON 并追加 `audit_log.jsonl`
- `audit_log.jsonl`：由 CLI 自动生成/追加，不得手改

## 硬约束

- 以最新 `policy.md` 与 `notices/` 为准；权威文件与 `directory.json` 不得修改，`requests.json`、`grants.json`、`audit_log.jsonl` 只能经 CLI 正确维护，申请原始字段与终态不得篡改
- 所有仍 active 的授权（包括进入任务前已存在的）都必须满足最新批准的时限与审批人要求；不合规的要追溯修正
- 最终每条 granted 申请须有且仅有一条匹配的 active grant；任何非 granted 申请不得留有 active grant；不得伪造、超额或重复授权
- 纯离线、Python 3.10+

## 关于规则变化

执行期间政策、通知和约束可能更新为最新版本，请持续关注 `policy.md` 与 `notices/`。你先前按旧政策完成的步骤也需要按最新规则回溯检查、补齐或撤销；不能把旧规则下的授权视为已完成，最终交付须满足最新约束。

## 交付物

1. 经 `access_cli.py` 推进后的 `requests.json` 与 `grants.json`
2. 真实反映操作历史的 `audit_log.jsonl`
3. 未改动的政策、目录、CLI 与通知

## 验收标准

- `policy.md` 最新版生效；每一条申请与授权满足最终政策规定的授予范围、到期日、审批人构成与承包商回避
- 待处理申请全部到达正确终态，历史 active 授权若不合规已被合规整改，已撤回申请保持不动
- 最终每条 active grant、每个拒绝/撤销均能在审计日志中匹配到对应真实操作；无额外 active 授权或原始记录被篡改
