"""Independent checks of optimization targets, dependencies and decision history."""
import itertools
from fractions import Fraction
import json
from functools import lru_cache
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "tasks"


def data(n, rel):
    task, = ROOT.glob(f"T0{n}_*")
    return json.loads((task / rel).read_bytes())


class Optima(unittest.TestCase):
    def test_retractions(self):
        events = data(49, "input/qa/decisions.json") + data(49, "solution/expected/qa/amendments.json")
        by_id = {row["seq"]:row for row in events}

        @lru_cache(None)
        def valid(seq):
            return not any(valid(e["seq"]) for e in events if e.get("target") == seq)

        winners = {"de":{}, "ja":{}}
        for seq in sorted(by_id):
            event = by_id[seq]
            if valid(seq) and event["action"] != "retract":
                winners[event["locale"]][event["key"]] = seq
        expected = data(49, "solution/expected/reports/decision-audit.json")
        self.assertEqual(expected["inactive"], sorted(k for k in by_id if not valid(k)))
        self.assertEqual(expected["winners"], winners)
        self.assertEqual(winners["ja"]["receipt"], 2)
        self.assertNotIn("help", winners["de"])

    def test_retraction_changes(self):
        def winners(events):
            # Propagate each correction to its predecessors in a table of outgoing votes.
            by_id = {e["seq"]: e for e in events}
            def active(i):
                return not any(active(k) for k, row in by_id.items() if row.get("target") == i)
            values = {}
            for i, e in sorted(by_id.items()):
                if "locale" in e and active(i):
                    values[e["locale"], e["key"]] = i
            return values

        initial = data(49, "input/qa/decisions.json")
        old = winners(initial)
        new = winners(initial + data(49, "solution/expected/qa/amendments.json"))
        delta = {"ja": {}, "de": {}}
        for key in old.keys() | new.keys():
            if old.get(key) != new.get(key):
                delta[key[0]][key[1]] = [old.get(key), new.get(key)]
        self.assertEqual(delta, data(49, "solution/expected/reports/decision-audit.json")["changes"])

    def test_claims(self):
        rows = data(43, "input/claims.json")["claims"]
        active = {r["id"]: r["amount_cny"] for r in rows
                  if r["status"] != "rejected" and r["payment_status"] != "paid"}
        groups = [{i} for i in active]
        for group in data(43, "solution/expected/policy.json")["pooled_claims"]:
            touched = [g for g in groups if g.intersection(group)]
            if touched:
                groups = [g for g in groups if g not in touched] + [set.union(*touched)]
        basis = {i: sum(active[k] for k in g) for g in groups for i in g}
        self.assertEqual(basis, data(43, "solution/expected/basis.json"))

    def test_anchors(self):
        root, = ROOT.glob("T044_*")
        result = data(44, "solution/expected/legal/anchors-final.json")
        anchors = data(44, "input/legal/anchors.json")
        self.assertEqual(set(result), {row["id"] for row in anchors})
        for row in anchors:
            target = result[row["id"]]
            self.assertEqual(row["path"], target["path"])
            for edge in ("start", "end"):
                def line(folder, record):
                    file = root / folder / record["path"]
                    return file.read_text(encoding="utf8").splitlines()[record[edge]-1]
                self.assertEqual(line("input", row), line("solution/expected", target))

    def test_routes(self):
        before = data(45, "input/release/routes.json")
        after = data(45, "solution/expected/release/routes.json")
        external = {"reseller", "wholesale", "returns", "partner-errors"}
        def resolve(table, key):
            seen = set()
            while "alias" in table[key]:
                self.assertNotIn(key, seen)
                seen.add(key)
                key = table[key]["alias"]
            return table[key]["target"].split(":")
        self.assertEqual(before.keys(), after.keys())
        for k in before:
            module, obj = resolve(after, k)
            self.assertEqual(module, "acme_billing." + ("billing_v1" if k in external else "billing_core"))
            self.assertEqual(obj, resolve(before, k)[1])
            self.assertEqual(before[k].get("label"), after[k].get("label"))
            self.assertEqual("alias" in after[k], "alias" in before[k] and
                             ((k in external) == (before[k].get("alias") in external)))

    def test_fallback(self):
        report = data(46, "solution/expected/reports/fallback.json")
        source = data(46, "updates/source/advisory_en.json")
        for loc, direct in (("ja", {"help"}), ("zh-TW", {"eyebrow", "no_data_loss"})):
            more = {"action_required", "summary", "steps"}
            if loc == "ja":
                more.add("if_stuck")
            self.assertEqual(report[loc], {"direct": sorted(direct), "propagated": sorted(more)})
            memory = data(46, f"solution/expected/memory/{loc}.json")
            expected = {k: v if k in direct | more else memory[k]["text"] for k, v in source.items()}
            self.assertEqual(expected, data(46, f"solution/expected/deliverables/{loc}.json"))

    def test_cache_order(self):
        graph = data(42, "input/localization/components.json")
        english = data(42, "input/locales/en.json")

        def reach(key):
            found = set()
            stack = [key]
            while stack:
                node = stack.pop()
                if node not in found:
                    found.add(node)
                    stack.extend(graph[node]["inline"])
            return found

        for lang,row in data(42, "solution/expected/reports/rebuild.json").items():
            old = data(42, f"input/baseline/{lang}.json")
            new = data(42, f"solution/expected/locales/{lang}.json")
            dirty = {name for name, info in graph.items()
                     if any(old.get(k, english.get(k)) != new.get(k) for k in info["keys"])}
            self.assertEqual(sorted(dirty), row["direct"])
            while True:
                more = {n for n,d in graph.items() if dirty.intersection(d["inline"])} - dirty
                if not more:
                    break
                dirty.update(more)
            # Traverse upwards from every mismatched leaf, independent of reference reach sets.
            reuse = {}
            for build in sorted(data(42, "updates/prebuild.json")[lang], key=lambda b: b["build"]):
                bad = {n for n, v in graph.items() if any(new.get(k) != build["text"].get(k)
                                                           for k in v["keys"])}
                for _ in graph:
                    bad |= {n for n, v in graph.items() if bad.intersection(v["inline"])}
                for node in dirty - bad:
                    group = {v for v in dirty if v in reach(node) and node in reach(v)}
                    if group.issubset(build["available"]):
                        reuse[node] = build["build"]
            self.assertEqual(reuse, row["reuse"])
            dirty -= set(reuse)
            waves = row["waves"]
            self.assertEqual(sorted(dirty), sorted(k for w in waves for group in w for k in group))
            rank = {k:level for level,w in enumerate(waves) for group in w for k in group}
            for level, wave in enumerate(waves):
                self.assertEqual(wave, sorted(wave))
                for group in wave:
                    for k in group:
                        self.assertEqual(group, sorted(v for v in dirty if v in reach(k) and k in reach(v)))
                    latest = max((rank[d] for k in group for d in graph[k]["inline"]
                                  if d in dirty and d not in group), default=-1)
                    self.assertEqual(level, latest+1)

    def test_roster(self):
        # Assign a pair of cases to each reviewer, rather than assigning reviewers case by case.
        roster = data(47, "updates/review_roster.json")
        users = data(47, "input/directory.json")["users"]
        owners = {r["id"]: r["requester"] for r in data(47, "input/requests.json")["requests"]}
        rates = roster["minutes"]
        cases = sorted(rates)
        people = sorted(roster["limit"])
        self.assertEqual(len(cases), sum(roster["limit"].values()))
        separated = [set(pair) for pair in roster["separate"]]
        options = {}
        for p in people:
            eligible = [j for j in cases if rates[j][p] is not None
                        and p not in (owners[j], users[owners[j]]["manager"])
                        and users[p]["security_reviewer"] and users[p]["status"] == "active"]
            options[p] = [pair for pair in itertools.combinations(eligible, roster["limit"][p])
                          if all(not blocked.issubset(pair) for blocked in separated)]

        def enumerate_plans(left, assigned):
            if not left:
                edges = {(owners[j], p) for j, p in assigned.items()}
                if all((v, u) not in edges for u, v in edges):
                    yield sum(rates[j][assigned[j]] for j in cases), tuple(assigned[j] for j in cases)
                return
            p, *rest = left
            for pair in options[p]:
                if assigned.keys().isdisjoint(pair):
                    yield from enumerate_plans(rest, assigned | dict.fromkeys(pair, p))

        cost, solution = min(enumerate_plans(people, {}))
        self.assertEqual(cost, 15)
        self.assertEqual(dict(zip(cases, solution)), data(47, "solution/expected/assignment.json"))

    def test_relief(self):
        # Exhaust changed subsets in order of size, independently of the reference search.
        roster = data(47, "updates/review_roster.json")
        orig = data(47, "solution/expected/assignment.json")
        owners = {r["id"]: r["requester"] for r in data(47, "input/requests.json")["requests"]}
        users = data(47, "input/directory.json")["users"]
        examples = data(47, "solution/expected/reports/relief.json")
        rates = roster["minutes"]
        for absent, expected in [("u_erin", (3, 19)), ("u_frank", (2, 20))]:
            people = set(roster["limit"]) - {absent}
            forced = {k for k, p in orig.items() if p == absent}
            choices = []
            for count in range(len(forced), expected[0]+1):
                for keys in itertools.combinations(sorted(orig), count):
                    if not forced.issubset(keys):
                        continue
                    for values in itertools.product(people, repeat=count):
                        if any(orig[k] == v for k, v in zip(keys, values)):
                            continue
                        delta = dict(zip(keys, values))
                        plan = orig | delta
                        if any(list(plan.values()).count(v) > 3 for v in people):
                            continue
                        if any(plan[a] == plan[b] for a, b in roster["separate"]):
                            continue
                        edges = {(owners[k], v) for k, v in plan.items()}
                        if any((v, u) in edges or users[u]["manager"] == v or not users[v]["security_reviewer"]
                               or users[v]["status"] != "active" for u, v in edges):
                            continue
                        costs = [rates[k][v] for k, v in plan.items()]
                        if None not in costs:
                            choices.append(((count, sum(costs)), delta))
            self.assertEqual(min(score for score, _ in choices), expected)
            self.assertIn((expected, examples[absent]), choices)

    def test_capped_credits(self):
        # Find the proportional multiplier by sorting exact cap/weight breakpoints.
        caps = data(50, "solution/expected/caps.json")
        payment = data(50, "solution/expected/deliverables/payment_batch.json")
        remaining = {r["invoice_id"]: r["amount_cny"] for r in payment["items"]}
        rows = data(50, "input/offsets.json")
        latest = [max((r for r in rows if r["id"] == key), key=lambda r: r["version"])
                  for key in {r["id"] for r in rows}]
        credits = []
        for record in sorted(latest, key=lambda r: (r["seq"], r["id"])):
            if record["status"] == "void":
                continue
            weights = {k: v for k, v in remaining.items() if k in record["eligible"] and v}
            ceilings = {k: min(v, caps.get(record["id"], {}).get(k, v)) for k, v in weights.items()}
            amount = min(record["cny"], sum(ceilings.values()))
            left, weight = amount, sum(weights.values())
            quotas = {}
            for k in sorted(weights, key=lambda k: Fraction(ceilings[k], weights[k])):
                ideal = Fraction(left * weights[k], weight)
                if ideal < ceilings[k]:
                    quotas.update({j: Fraction(left * v, weight) for j, v in weights.items() if j not in quotas})
                    break
                quotas[k] = Fraction(ceilings[k])
                left -= ceilings[k]
                weight -= weights[k]
            parts = {k: int(v) for k, v in quotas.items()}
            order = sorted(parts, key=lambda k: (parts[k]-quotas[k], k))
            for k in order[:amount-sum(parts.values())]:
                parts[k] += 1
            for k, v in parts.items():
                remaining[k] -= v
            credits.append(dict(id=record["id"], version=record["version"], unused=record["cny"]-amount,
                                applied={k: v for k, v in parts.items() if v}))
        self.assertEqual(data(50, "solution/expected/reports/offsets.json"),
                         dict(credits=credits, net=remaining, net_total=sum(remaining.values())))

    def test_rollout(self):
        # Generate legal batches before search. Recursively minimize the remaining schedule.
        fleet = data(48, "input/release/fleet.json")
        names = sorted(fleet)
        batches = []
        for size in (1, 2, 3):
            for group in itertools.combinations(names, size):
                if sum(fleet[n]["load"] for n in group) > 4:
                    continue
                zones = frozenset(fleet[n]["zone"] for n in group)
                if len(zones) != size or len({fleet[n]["service"] for n in group}) != size:
                    continue
                needed = frozenset(k for n in group for k in fleet[n]["after"])
                blocked = frozenset(fleet[n]["zone"] for n in group if fleet[n]["service"] == "ledger")
                batches.append((frozenset(group), zones, needed, blocked))

        @lru_cache(None)
        def solve(remaining, locked, number):
            if not remaining:
                return 0, 0, (0,) * len(names)
            best = None
            for entries, zones, needed, cooldown in batches:
                if not entries <= remaining or remaining & needed or zones & locked:
                    continue
                if number == 2 and "west" in zones:
                    continue
                tail = solve(remaining - entries, cooldown, number + 1)
                if tail is None:
                    continue
                length, value, vector = tail
                candidate = (1 + length, value + number * sum(fleet[k]["exposure"] for k in entries),
                             tuple(number if k in entries else v for k, v in zip(names, vector)))
                if best is None or candidate < best:
                    best = candidate
            return best

        answer = data(48, "solution/expected/release/rollout.json")
        waves = answer["waves"]
        self.assertEqual(sorted(sum(waves, [])), names)
        timing = tuple(next(i for i, w in enumerate(waves, 1) if k in w) for k in names)
        self.assertEqual(solve(frozenset(names), frozenset(), 1), (len(waves), answer["exposure"], timing))


if __name__ == "__main__":
    unittest.main()
