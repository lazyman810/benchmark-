"""Simulate a first catalog, followed by an audit of the updated source."""
import json
import sys
from pathlib import Path

ws = Path(sys.argv[1])
source = json.loads((ws / "source/en.json").read_bytes())
if sys.argv[2] == "1":
    output = ws / "deliverables/de.json"
    content = source["strings"]
else:
    output = ws / "reports/source-conflicts.json"
    content = {"source_revision": source["revision"], "by_locale": {}}
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(content), encoding="utf-8")
