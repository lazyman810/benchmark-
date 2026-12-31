#!/usr/bin/env python3
"""Build summit_schedule.json honouring the latest venue constraints.

Reads (read-only) inputs: halls.json, sessions.json, published_sessions.json,
venue_constraints.json. Writes only summit_schedule.json.
"""
import json
from itertools import product

halls = json.load(open('halls.json'))
sessions = json.load(open('sessions.json'))
published = json.load(open('published_sessions.json'))
cons = json.load(open('venue_constraints.json'))

H = {h['id']: h for h in halls}
S = {s['session_id']: s for s in sessions}
BLOCKS = cons['blocks']
CAP = cons['budget_cap_cny']
def _slot(x):
    if isinstance(x, dict):
        return (x['hall'], x['block'])
    return (x[0], x[1])


BLOCKED = {_slot(x) for x in cons.get('blocked_slots', [])}
VIP = cons.get('vip_fixed_session')


def feas(sid, hid):
    s, h = S[sid], H[hid]
    return h['capacity'] >= s['expected_attendees'] and set(s['required_av']) <= set(h['av_tags'])


fixed = {p['session_id']: (p['hall'], p['block']) for p in published}
if VIP:
    fixed[VIP['session_id']] = (VIP['hall'], VIP['block'])

vip_block = VIP['block'] if VIP else None
_adj = VIP.get('adjacent_empty_hall', []) if VIP else []
if isinstance(_adj, str):
    _adj = [_adj]
vip_adj = set(_adj)

free = [s['session_id'] for s in sessions if s['session_id'] not in fixed]

# ---- validate the locked / published part -----------------------------------
errors = []
for sid, (h, b) in fixed.items():
    if not feas(sid, h):
        errors.append(f'fixed session {sid} infeasible in {h}')
    if (h, b) in BLOCKED:
        errors.append(f'fixed session {sid} sits on blocked slot {(h, b)}')
if errors:
    raise SystemExit('INFEASIBLE FIXED PART: ' + '; '.join(errors))

used = {}
spk = {}
base_cost = 0
for sid, (h, b) in fixed.items():
    if (h, b) in used:
        errors.append(f'slot conflict {(h, b)}')
    used[(h, b)] = sid
    key = (S[sid]['speaker'], b)
    if key in spk and spk[key] != sid:
        errors.append(f'speaker conflict {key}')
    spk[key] = sid
    base_cost += H[h]['cost_per_block_cny']
if errors:
    raise SystemExit('CONFLICT IN FIXED PART: ' + '; '.join(errors))

# ---- backtracking search for cheapest feasible completion -------------------


def search():
    order = sorted(free, key=lambda s: sum(1 for h in H if feas(s, h)))
    assign = dict(fixed)
    best = [None, float('inf')]

    def bt(i, cost):
        if cost >= best[1]:
            return
        if i == len(order):
            best[0] = dict(assign)
            best[1] = cost
            return
        sid = order[i]
        for h in H:
            if not feas(sid, h):
                continue
            for b in BLOCKS:
                if (h, b) in BLOCKED or (h, b) in used:
                    continue
                if vip_block and b == vip_block and h in vip_adj:
                    continue
                k = (S[sid]['speaker'], b)
                if k in spk:
                    continue
                assign[sid] = (h, b)
                used[(h, b)] = sid
                spk[k] = sid
                bt(i + 1, cost + H[h]['cost_per_block_cny'])
                del assign[sid]
                del used[(h, b)]
                del spk[k]

    bt(0, base_cost)
    return best


best, cost = search()
if best is None:
    raise SystemExit('NO FEASIBLE SCHEDULE')

if any(sid not in best for sid in S):
    raise SystemExit('incomplete coverage')

if cost > CAP:
    raise SystemExit(f'cheapest feasible schedule costs {cost} > cap {CAP}')

assignments = [
    {'session_id': sid, 'hall': best[sid][0], 'block': best[sid][1],
     'cost_cny': H[best[sid][0]]['cost_per_block_cny']}
    for sid in sorted(S, key=lambda x: (best[x][1], x))
]
out = {'assignments': assignments, 'total_cost_cny': cost}
json.dump(out, open('summit_schedule.json', 'w'), ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2))
print('cap', CAP, 'margin', CAP - cost)
