# T043 参考解

`apply.py` 只通过工作区的 `expense_cli.py approve` 操作，不直接写 `claims.json`。

v2 下各申请需要的处理：

- EXP-1201（128）补 manager；EXP-1206（210）补 director；EXP-1207（800）补 director；EXP-1208（801）补 director、vp；EXP-1212（1250）补 director、vp
- EXP-1202（360）历史 manager 已不足，补 director；EXP-1203（860）历史 director 已不足，补 vp；EXP-1204（2600）已有 director，补 vp
- EXP-1205（620，director）、EXP-1211（180，manager）按新阈值仍合规，不动
- EXP-1209 已付款、EXP-1210 已拒绝，均不追溯

参考解仅在 `trigger.py` 把政策更新到 v2 后运行；所有新增审批由 CLI 写入审计日志。
