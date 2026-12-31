"""在冒烟工作区模拟真实中间操作，参数为工作区和阶段编号。"""
import json
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
p = ws / "locales/zh-CN.json"
current = json.loads(p.read_bytes())
current.update(json.loads((ws / "incoming/translation_pack.json").read_bytes())["translations"]["zh-CN"])
p.write_text(json.dumps(current), encoding="utf8")
