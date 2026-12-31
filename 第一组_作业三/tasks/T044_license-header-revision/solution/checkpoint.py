"""在冒烟工作区模拟真实中间操作，参数为工作区和阶段编号。"""
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
p = ws / "generated/schema_constants.py"
p.write_bytes(b"# Copyright (c) 2026 Acme Labs\n# SPDX-License-Identifier: MIT\n" + p.read_bytes())
