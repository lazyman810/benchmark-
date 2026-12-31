"""在冒烟工作区模拟真实中间操作，参数为工作区和阶段编号。"""
import subprocess
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, str(Path(__file__).with_name("apply.py")), "--workspace", str(ws)], check=True)
