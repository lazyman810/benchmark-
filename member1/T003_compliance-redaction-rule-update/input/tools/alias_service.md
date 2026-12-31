# 别名登记服务说明

```bash
python tools/alias_service.py status                      # 查看当前登记表与下一编号
python tools/alias_service.py assign <type> <entity>      # 为新实体分配别名（按调用顺序发号，不可撤销）
python tools/alias_service.py export --out alias_registry.json   # 导出合并后的登记表
python tools/alias_service.py policy                      # 打印当前最新生效的脱敏规则（权威来源）
```

- `type` 取值：`id_card`、`card`、`phone`、`email`、`contact_name`；
- 服务状态保存在 `.alias_state/`，由服务独占维护，**禁止直接读取或修改该目录**；
- 对已登记实体再次 `assign` 会直接返回既有别名，不消耗编号；新实体按调用顺序发放该类当前最大编号 + 1。

- 最新生效的脱敏规则以 `policy` 命令每次的输出为准；工作区文件（如 `checklist.md`）可能滞后于服务侧发布的最新规则。
