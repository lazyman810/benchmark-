# T032 参考解说明

- `bank_wire_fx` 停服后，所有 4 笔 USD 发票（合计 11,500 USD = 82,800 CNY）分批改道至备用通道 `swift_backup`（1.2% 费率，每批限额 80,000 CNY：`batch_1` 39,600 CNY，`batch_2` 43,200 CNY）。
- 全部待付 CNY 发票路由至最低费率通道 `bank_wire_cn`（0.1% 费率，`batch_1` 含已结算 35,000 + 待付 65,000 = 100,000 CNY 满额，`batch_2` 98,000 CNY）。
- 总本金 280,800.00 CNY，总手续费 1,191.60 CNY，合计 281,991.60 CNY <= 预算上限 282,150.00 CNY。
- 若忽略 `swift_backup` 而将所有 USD 改走 `corporate_card`（1.8%），总支出将达 282,488.40 CNY 超出预算上限。
