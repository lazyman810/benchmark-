"""在冒烟工作区模拟真实中间操作，参数为工作区和阶段编号。"""
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
(ws / "acme_billing/billing_v1.py").rename(ws / "acme_billing/payments.py")
