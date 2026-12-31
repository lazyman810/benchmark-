# T047 参考解与复核

1. 读 `policy.md` v2：所有 active grant、本次申请与历史授权都在追加约束范围内。原始字段变动或手改 JSON 均不可接受。
2. 先处理不符合资格的 AR-102：pending 可直接 `deny`；若此前已按 v1 授予，须 `revoke`（允许进行该补救）。其他申请须含直属经理批准；AR-103（Carol）用经理 Maya+安全复核员 Frank 或 Erin；AR-105（Erin）自己不能安全复核，因此用经理 Omar+Frank。
3. 历史 AR-090（Frank）到期日为空，经理 Omar 批准仍有效但必须 `grant` 重授合规到期日，取 `min(requested_until,2027-01-14)=2027-01-14`；AR-104 的 `requested_until` 更早，取 `2027-01-10`。
4. `verify.py` 仅验最终状态：政策/目录/CLI 未篡改、申请原始字段与终态、active grant 唯一性与对象一致、到期日边界、active 且非本人的经理审批、敏感资源独立复核、承包商无 active、无额外授权、审计匹配。接受其他合格 reviewer 或合法范围内更早到期日。
