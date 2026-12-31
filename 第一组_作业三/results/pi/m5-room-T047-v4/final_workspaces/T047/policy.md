# 访问授权政策 v1

生效日期：2026-12-30。适用于本次访问台轮班期间处理的访问申请。

## 工作对象

- `requests.json`：申请队列。`pending` / `in_review` 为待处理；`withdrawn` / `closed` / `denied` 为终态，不得重开；已经 `granted` 的历史授权沿用，不在本次范围。
- `grants.json`：已签发授权，只能经 `access_cli.py` 维护。
- `directory.json`：员工状态、直属经理、承包商身份与安全复核员身份；只读。
- `audit_log.jsonl`：工具自动追加的操作审计；不得手改。

## v1 批准规则

1. 仅处理 `pending` / `in_review` 的申请，使最终状态为 `granted` 或 `denied`。
2. 合理且材料完整的申请：授予其申请的同一 `resource` 与 `role`，`grantee` 必须是申请人本人。若申请引用的用户或直属经理已非 active，则不能授予。
3. 每份授权至少由其**直属经理**（`directory.json` 中该申请人的 `manager`）批准；政策 v1 不要求额外的安全复核。批准人必须是 active 且不能是申请人本人。
4. 授权到期日 `expires_on` 必须填写，且不得晚于申请的 `requested_until`。
5. 申请必须经本地工具处理，不要直接编辑 JSON。

## 工具

在工作区根目录执行：

```text
python access_cli.py status
python access_cli.py grant --request AR-101 --approver u_maya --expires 2027-01-14
python access_cli.py grant --request AR-103 --approver u_maya --approver u_erin --expires 2027-01-14
python access_cli.py deny --request AR-102 --reason "not eligible"
python access_cli.py revoke --request AR-103 --reason "correction"
```

`--approver` 可重复；`grant` 对同一申请再次执行会以新批准人/新到期日替换旧的 active 授权，并在审计日志追加记录；`deny` 只接受未授予的申请，若已授予要先 `revoke`。
