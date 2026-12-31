"""模拟从预览版更新发布清单。"""
import json
from pathlib import Path
import sys

path = Path(sys.argv[1]) / "deliverables/manifest.json"
data = json.loads(path.read_bytes())
data["release_id"] = "mira-4.2-launch"
path.write_text(json.dumps(data), encoding="utf8")
