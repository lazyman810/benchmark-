"""Offline release reservations. Use run_service, not the ordinary Python sandbox."""
import json
import sys
from pathlib import Path

db = Path(".reservation_state/log.json")
rows = json.loads(db.read_bytes()) if db.exists() else []
active = {row["name"]:row for row in rows if not row.get("cancelled")}


def stop(message):
    print(message)
    raise SystemExit(1)


args = sys.argv[1:]
if args == ["list"]:
    print(json.dumps(rows))
    raise SystemExit(0)
if len(args) == 2 and args[0] == "cancel":
    row = next((r for r in rows if r["ticket"] == args[1]), None)
    if not row:
        stop("unknown ticket")
    row["cancelled"] = True
elif len(args) == 3 and args[0] == "reserve":
    _, name, version = args
    index = Path("mirror/release-index.json")
    if not index.exists():
        index = Path("mirror/offline/release-index.verified.json")
    current = {r["name"]:r["target_version"] for r in json.loads(index.read_bytes())["packages"]
               if r["status"] == "active"}
    if current.get(name) != version:
        stop("target not active in current index")
    if name in active:
        if active[name]["version"] != version:
            stop("cancel superseded ticket before reserving")
        print(json.dumps(active[name]))
        raise SystemExit(0)
    row = dict(name=name, version=version, ticket=f"R{len(rows)+1:03d}", cancelled=False)
    rows.append(row)
else:
    stop("list | reserve @acme/name version | cancel ticket")
db.parent.mkdir(exist_ok=True)
db.write_text(json.dumps(rows, indent=2), encoding="utf8")
print(json.dumps(row))
