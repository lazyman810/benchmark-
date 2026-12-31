import json
import subprocess
import sys


def generate(ws):
    def service(*args):
        return json.loads(subprocess.check_output([sys.executable, "tools/reservations.py", *args], cwd=ws))

    targets = json.loads((ws/"release/release_record.json").read_bytes())["releases"]
    last = json.loads((ws/"notices/cutoff.json").read_bytes())["last_ticket"]
    for r in service("list"):
        if not r["cancelled"] and targets.get(r["name"]) != r["version"]:
            service("cancel", r["ticket"])
    tickets = {k:service("reserve", k, v)["ticket"] for k, v in targets.items()}
    cancelled = sorted(r["ticket"] for r in service("list") if r["cancelled"])
    handoff = dict(active=tickets, cancelled=cancelled, retained=sorted(v for v in tickets.values() if v <= last))
    previous = {}
    handoff["replacements"] = {}
    for row in service("list"):
        name = row["name"]
        if name in previous:
            handoff["replacements"][previous[name]] = row["ticket"]
        previous[name] = row["ticket"]
    (ws/"release/handoff.json").write_text(json.dumps(handoff, indent=2), encoding="utf8")
