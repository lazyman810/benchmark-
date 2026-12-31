# T045 参考解

最终采用 v2 指令而非 v1：

1. 将原 `billing_v1.py` 的完整实现移到 `acme_billing/billing_core.py`；`BillingError`、`charge`、`refund` 的代码与行为不变。
2. `acme_billing/billing_v1.py` 恢复为兼容垫片，仅 `from .billing_core import BillingError, charge, refund` 并声明 `__all__`；旧、新入口指向同一对象。
3. 将 `acme_billing/__init__.py`、`reporting.py`、`scripts/monthly_report.py`、`tests/test_billing.py` 和 README Quickstart 的引用改为 `billing_core`；不残留 `payments.py`。
4. 运行 `python -m unittest discover -s tests`（7 项）与 `python scripts/monthly_report.py` 验证行为保持。

`apply.py` 用于冒烟测试：直接恢复到 `expected/` 对应的最终工作区。`expected/` 是触发后满足 v2 的参考状态。
