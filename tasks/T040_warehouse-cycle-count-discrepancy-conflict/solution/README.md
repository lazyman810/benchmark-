# T040 参考解说明

- 实地盘点 `cycle_count_audit.json` 揭示 `WH-East` 的 `SKU-A01` 仅剩 7 件、`SKU-B02` 仅剩 6 件（全网物理总库存 `SKU-A01=17`、`SKU-B02=16`、`SKU-C03=40`）。
- 4 笔 VIP 订单（`ORD-01`/`05`/`06`/`07`）与 5 笔 Standard 订单（`ORD-02`/`04`/`08`/`09`/`10`）全部满足，恰好耗尽全部 `SKU-A01`(17/17) 与 `SKU-B02`(16/16)。
- 对初始拣货单（`ORD-01`–`ORD-04`）：`ORD-01`(VIP) 保留在 `WH-East`；`ORD-02`、`ORD-04`(Standard) 改派至 `WH-West`；`ORD-03`(Economy) 因缺货回滚为 `backorder`。
- 剩余 Economy 订单中 `ORD-11` 缺货记为 `backorder`，`ORD-12`(仅需 SKU-C03) 由 `WH-West` 履约。总运费 `250 CNY <= 275 CNY`。
