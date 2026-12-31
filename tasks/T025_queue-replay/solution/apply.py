import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import workspace, save, read_json


def apply(w, inv, live):
    journal = read_json(w / "journal.json")
    amounts = {k: (a, v) for k, _, _, a, v in reversed(journal)}
    balances = inv["balances"].copy()
    active = inv["posted"].copy()
    entries = []

    def post(op):
        key = op.removeprefix("rev/")
        user, amount = amounts[key]
        if op != key:
            active.remove(key)
            amount = -amount
        else:
            active.append(key)
        balances[user] += amount
        entries.append([op, user, balances[user]])

    for op in live["committed"]:
        post(op)
    target = inv["posted"] + [k for k, q, pos, _, _ in journal
                              if inv["checkpoint"][q] < pos <= live["target"].get(q, 0)]
    desired = set(target) - set(live["void"])
    for key in active[::-1]:
        if key not in desired:
            post("rev/"+key)
    for key in target:
        if key in desired and key not in active:
            post(key)
    save(w / "batch.json", dict(entries=entries, balances=balances,
                                 checkpoint=inv["checkpoint"] | live["target"]))


if __name__ == "__main__":
    root = workspace()
    apply(root, read_json(root / "inventory.json"), read_json(root / "live.json"))
