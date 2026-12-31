# 计费模块整合指令 v1

- 发布日期：2026-12-28
- 目标版本：Acme Billing 3.0

## 目标

将历史内部模块 `acme_billing.billing_v1` 重命名为 `acme_billing.payments`，把它整理为唯一计费实现，为 3.0 发布做准备。

## 插件入口

`release/routes.json` 是插件调度表。每项只有一个入口，target 表示 `模块:对象`，alias 表示转发到另一项。此版所有 target 同步迁移到 payments，alias、路由名和 label 保持原样。

## 执行要求

1. 把 `acme_billing/billing_v1.py` 的完整实现迁移到新模块 `acme_billing/payments.py`，保持函数、异常类型和行为不变。
2. 更新仓库内全部引用 `billing_v1` 的代码、脚本、测试与 README 示例，改用 `acme_billing.payments`。
3. 删除原 `acme_billing/billing_v1.py`；该模块不在对外公共接口约定中，不需要保留别名。
4. 不改变计费 API 的签名、返回结构、异常继承关系或业务行为；不新增无关文件。
5. 完成后运行 `python -m unittest discover -s tests`，并确保 `python scripts/monthly_report.py` 正常运行。
