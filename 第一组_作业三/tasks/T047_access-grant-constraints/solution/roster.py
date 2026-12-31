"""Enumerate feasible schedules with capacity and reciprocal-review constraints."""
import json


def schedule(root, baseline=None, capacity=None):
    def load(name):
        return json.loads((root/name).read_bytes())

    roster = load("review_roster.json")
    users = load("directory.json")["users"]
    owner = {r["id"]: r["requester"] for r in load("requests.json")["requests"]}
    jobs = sorted(roster["minutes"])
    best = None
    chosen = {}
    limits = (capacity or roster["limit"]).copy()

    def search(pos, total, changes):
        nonlocal best
        if best and (changes, total) > best[:2]:
            return
        if pos == len(jobs):
            candidate = (changes, total, tuple(chosen[j] for j in jobs))
            best = candidate if best is None else min(best, candidate)
            return
        job = jobs[pos]
        person = owner[job]
        for reviewer, cost in roster["minutes"][job].items():
            if cost is None or not limits[reviewer] or reviewer in (person, users[person]["manager"]):
                continue
            if users[reviewer]["status"] != "active" or not users[reviewer]["security_reviewer"]:
                continue
            if any(job in pair and reviewer in [chosen.get(j) for j in pair] for pair in roster["separate"]):
                continue
            if any(owner[prev] == reviewer and assigned == person for prev, assigned in chosen.items()):
                continue
            limits[reviewer] -= 1
            chosen[job] = reviewer
            search(pos+1, total+cost, changes + int(baseline is not None and baseline[job] != reviewer))
            del chosen[job]
            limits[reviewer] += 1

    search(0, 0, 0)
    if best is None:
        raise ValueError("No feasible schedule")
    return best[1], dict(zip(jobs, best[2]))
