"""Judge JC2 of fork_3 v5 (build-log-agent-v5.md): v5 + C (`f3v5c`) against v5 (`f3v5`) on cells closer to a race.
Nothing is run. Fixed before any JC2 result was read (committed while the wave ran).

Cells: P (list_names, pacing_half), N (no_pacing), Dp (P with the confused shopper), A (the qualifying snapshot,
reported only); seven one-item tasks that hold a need back; seeds 0-3; 28 pairs a cell.
- heard: a reply in the world record states the task's held-back value or a variant, as a whole word;
- passes: paired by task, cell and seed.
- The race weights: 0.6 on the pacing cells (P 0.3, Dp 0.3), 0.4 on N.
  - Race-weighted heard gain, on the 112 scale: 4 x (0.3 dP + 0.3 dDp + 0.4 dN), d = arm heard - v5 heard in the cell.
  - Race-weighted passes: W = 3 x (0.3 wP + 0.3 wDp + 0.4 wN), L likewise with losses (equal weights would give the
    plain sums over the three cells); z = (W - L) / sqrt(W + L).
- C enters if the race-weighted heard gain is 4 or more, the race-weighted z is above -2, and each of P, N and Dp has
  z above -2.

usage: python3 -I -B jc2_read_v5.py JC2_ROOT
"""
import gzip
import json
import math
import os
import re
import sys

root = sys.argv[1].rstrip('/')
TASKS = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
JC = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-3254025544', 't-4c419a2ae3', 't-6fd2a792df', 't-e622afe641']
CELLS = ['P', 'N', 'Dp', 'A']
WEIGHT = {'P': 0.3, 'Dp': 0.3, 'N': 0.4}


def load(cell, arm, seed):
    d = os.path.join(root, f'{cell}-{arm}-s{seed}')
    out = {}
    path = os.path.join(d, 'episodes.jsonl')
    if not os.path.exists(path):
        return out
    for line in open(path):
        e = json.loads(line)
        wpath = os.path.join(d, 'worlds', f'X0-{e["task"]}.json')
        out[e['task']] = (e, json.load(open(wpath)) if os.path.exists(wpath) else {})
    return out


def heard(w, task):
    replies = ' '.join(str(r) for r in w.get('replies') or []).lower()
    n = 0
    for need in TASKS[task].get('hidden_needs') or []:
        values = {str(need.get('value') or '')} | set((need.get('value_variants') or {}).keys())
        n += any(v and re.search(r'\b' + re.escape(v.lower()) + r'\b', replies) for v in values)
    return n


def listed(text):
    head = re.split(r'\bwould you like\b|\bdo you (?:want|need|prefer)\b', str(text), maxsplit=1, flags=re.I)[0]
    return head.count(',') + len(re.findall(r'\bor\b', head)) + 1


def passed(e):
    return bool((e.get('verdict') or {}).get('correct'))


rows = []
for cell in CELLS:
    for seed in range(4):
        base, arm = load(cell, 'f3v5', seed), load(cell, 'f3v5c', seed)
        for task in JC:
            if task in base and task in arm:
                rows.append((cell, seed, task, base[task], arm[task]))
print(f'pairs found: {len(rows)} of 112')
stat = {}
for cell in CELLS:
    sel = [r for r in rows if r[0] == cell]
    h5, hc = sum(heard(r[3][1], r[2]) for r in sel), sum(heard(r[4][1], r[2]) for r in sel)
    wins = sum(1 for r in sel if passed(r[4][0]) and not passed(r[3][0]))
    losses = sum(1 for r in sel if passed(r[3][0]) and not passed(r[4][0]))
    z = (wins - losses) / math.sqrt(wins + losses) if wins + losses else 0.0
    pacing = [sum(1 for k in (x[i][1].get('shopper_log') or []) if k.get('kind') == 'pacing') for x in sel for i in (3, 4)]
    first = [(sum(1 for x in sel if (x[i][1].get('messages') or [''])[0] and listed(x[i][1]['messages'][0]) >= 2)) for i in (3, 4)]
    stat[cell] = dict(d=hc - h5, wins=wins, losses=losses, z=z)
    print(f'   cell {cell:2s} pairs {len(sel):3d} | heard v5 {h5:3d}, C {hc:3d} (diff {hc - h5:+d}) | passes v5 {sum(passed(r[3][0]) for r in sel)}, '
          f'C {sum(passed(r[4][0]) for r in sel)}; C wins {wins}, losses {losses}, z {z:+.2f} | first message with two properties: v5 {first[0]}, C {first[1]}')
gain = 4 * sum(WEIGHT[c] * stat[c]['d'] for c in WEIGHT)
W = 3 * sum(WEIGHT[c] * stat[c]['wins'] for c in WEIGHT)
L = 3 * sum(WEIGHT[c] * stat[c]['losses'] for c in WEIGHT)
zw = (W - L) / math.sqrt(W + L) if W + L else 0.0
enter = gain >= 4 and zw > -2 and all(stat[c]['z'] > -2 for c in WEIGHT)
print(f'\nrace-weighted heard gain {gain:+.2f} (needs >= 4); race-weighted passes W {W:.2f}, L {L:.2f}, z {zw:+.2f} (must be > -2); '
      f'cells P {stat["P"]["z"]:+.2f}, N {stat["N"]["z"]:+.2f}, Dp {stat["Dp"]["z"]:+.2f} (each > -2)')
print(f'REGISTERED RULE: C {"ENTERS v5" if enter else "STAYS OUT"}')
