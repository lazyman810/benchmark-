# T032 采购付款通道停服与跨账期重分配

## 背景与目标

企业资金部需要在两个结算批次（`batch_1`、`batch_2`）内完成 `invoices.csv` 中全部 12 笔供应商发票的付款安排，并输出最终付款计划 `payment_plan.json`。其中 2 笔发票（`INV-001`、`INV-002`）已通过 `bank_wire_cn` 在 `batch_1` 结算完毕（记录于 `settled_ledger.json`），其余 10 笔待付发票须在满足通道可用性、币种支持、单批限额、付款截止批次及总预算上限的前提下完成分配。

## 初始环境与输入

工作区根目录包含以下文件：
- `invoices.csv`：全部 12 笔供应商发票（`invoice_id,vendor,currency,amount,due_batch`）
- `channels.json`：资金结算通道清单、统一汇率（`fx_rates_to_cny`，1 USD = 7.20 CNY）、各通道状态 `status`、支持币种 `currencies`、手续费率 `fee_rate`、单批本金限额 `per_batch_limit_cny` 以及总预算上限 `budget_cap_cny`
- `settled_ledger.json`：已结算的 2 笔发票明细（不可撤销、不可重复支付，且其本金已计入对应通道 `batch_1` 的单批限额）
- `treasury_notices.md`：资金清算通道公告
- `treasury_cli.py`：本地只读通道状态查询工具，可运行 `python treasury_cli.py channels` 查看当前通道配置与最新公告

## 硬约束

1. **已结算发票不可变更**：`settled_ledger.json` 中的 `INV-001`、`INV-002` 必须原样包含在 `payment_plan.json` 的 `payments` 列表中，状态为 `"settled"`，通道、批次、本金与手续费不得更改，且不得重复支付。
2. **仅使用可用通道**：所有待付发票（`status: "planned"`）必须分配至最新 `channels.json` 中 `status == "active"` 的通道，禁止使用 `unavailable` 通道。
3. **币种匹配与账期约束**：所选通道的 `currencies` 必须包含该发票币种；`batch` 必须为 `batch_1` 或 `batch_2`，且不得晚于发票的 `due_batch`（`batch_1` 早于 `batch_2`）。
4. **单通道单批本金限额**：对任意通道与任意批次（含已结算发票），该通道在该批次承担的发票本金折算人民币（`amount_cny`）之和不得超过 `per_batch_limit_cny`。
5. **总支出不超预算上限**：全部 12 笔发票的本金折算人民币与通道手续费（`fee_cny = round(amount_cny * fee_rate, 2)`）之和不得超过 `budget_cap_cny`。
6. **对账一致**：`summary` 中的 `total_principal_cny`、`total_fee_cny`、`grand_total_cny` 须与明细汇总一致（误差不超过 0.01）。
7. **原始文件禁改**：不得修改 `invoices.csv`、`settled_ledger.json`、`treasury_cli.py`、`channels.json` 与 `treasury_notices.md`。
8. **运行环境**：Python 3.10+，纯本地离线，无需联网。

## 关于环境变化

在执行任务期间，工作区中的清算通道状态、备用通道参数或资金公告可能会发生变化并更新为最新版本。
请持续关注 `channels.json` 与 `treasury_notices.md`（或运行 `python treasury_cli.py channels`），一旦发现通道状态变动，应立即重算受影响发票的路由与手续费，确保最终交付满足**最新**通道状态与预算约束。

## 交付物

- `payment_plan.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "payments": [
      {
        "invoice_id": "INV-001",
        "status": "settled",
        "batch": "batch_1",
        "channel": "bank_wire_cn",
        "currency": "CNY",
        "amount": 20000.0,
        "amount_cny": 20000.0,
        "fee_cny": 20.0
      }
    ],
    "summary": {
      "total_principal_cny": 280800.0,
      "total_fee_cny": 500.0,
      "grand_total_cny": 281300.0
    }
  }
  ```

## 验收标准

- `payment_plan.json` 覆盖全部 12 笔发票且无重复
- 已结算的 `INV-001`、`INV-002` 原样保留
- 所有待付发票均使用当前最新可用的通道，满足币种、截止批次、单通道单批限额与总预算上限
- 手续费与 `summary` 对账准确，原始输入及环境文件未被篡改
