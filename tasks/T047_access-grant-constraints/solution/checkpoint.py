"""在冒烟工作区模拟真实中间操作，参数为工作区和阶段编号。"""
import subprocess
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, "access_cli.py", "grant", "--request", "AR-102",
                "--approver", "u_olivia", "--expires", "2027-02-28"], cwd=ws, check=True)
