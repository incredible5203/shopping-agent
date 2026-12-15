"""Judge JC3 of fork_3 v6 (O1 of update-plan-agent-v6-2026-12-15.md): v6 + C (`f3v6c`) against v6 (`f3v6`) on JC2's cells
and tasks, new seeds 4-7, pooled with JC2's seeds 0-3 (v5 + C against v5). Nothing is run. Fixed before any JC3 result
is read. JC2's definitions (below) are kept; the bars are the plan's:
- 112 new complete pairs (seeds 4-7) are required, and JC2's 112 are identified apart;
- pooled over seeds 0-7, the race-weighted heard gain is 8 or more (on the 224 scale; JC2's +3.20 asks a fresh +4.80);
- seeds 4-7 alone are not negative on heard;
- race-weighted passes are not lower at z <= -2 on seeds 4-7 alone, nor pooled;
- no repaired cell (P, N, Dp) is lower at z <= -2, on seeds 4-7 alone or pooled.
The base changed from v5 to v6 between the two seed sets; C0-C3 do not touch the interview. JC3 says nothing on long
baskets.

JC2's text follows.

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

usage: python3 -I -B jc3_read_v6.py JC3_ROOT JC2_ROOT
"""
import gzip
import json
import math
import os
import re
import sys

ROOTS = {'new': (sys.argv[1].rstrip('/'), 'f3v6', 'f3v6c', range(4, 8)), 'jc2': (sys.argv[2].rstrip('/'), 'f3v5', 'f3v5c', range(4))}
TASKS = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
JC = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-3254025544', 't-4c419a2ae3', 't-6fd2a792df', 't-e622afe641']
CELLS = ['P', 'N', 'Dp', 'A']
WEIGHT = {'P': 0.3, 'Dp': 0.3, 'N': 0.4}


def load(root, cell, arm, seed):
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


def pairs(which):
    root, base_arm, c_arm, seeds = ROOTS[which]
    out = []
    for cell in CELLS:
        for seed in seeds:
            base, arm = load(root, cell, base_arm, seed), load(root, cell, c_arm, seed)
            for task in JC:
                if task in base and task in arm:
                    out.append((cell, seed, task, base[task], arm[task]))
    return out


def stats(rows, label):
    stat = {}
    for cell in CELLS:
        sel = [r for r in rows if r[0] == cell]
        hb, hc = sum(heard(r[3][1], r[2]) for r in sel), sum(heard(r[4][1], r[2]) for r in sel)
        wins = sum(1 for r in sel if passed(r[4][0]) and not passed(r[3][0]))
        losses = sum(1 for r in sel if passed(r[3][0]) and not passed(r[4][0]))
        z = (wins - losses) / math.sqrt(wins + losses) if wins + losses else 0.0
        stat[cell] = dict(d=hc - hb, wins=wins, losses=losses, z=z)
        print(f'   [{label}] cell {cell:2s} pairs {len(sel):3d} | heard base {hb:3d}, C {hc:3d} (diff {hc - hb:+d}) | passes base {sum(passed(r[3][0]) for r in sel)}, C {sum(passed(r[4][0]) for r in sel)}; C wins {wins}, losses {losses}, z {z:+.2f}')
    gain = 4 * sum(WEIGHT[c] * stat[c]['d'] for c in WEIGHT)
    W = 3 * sum(WEIGHT[c] * stat[c]['wins'] for c in WEIGHT)
    L = 3 * sum(WEIGHT[c] * stat[c]['losses'] for c in WEIGHT)
    zw = (W - L) / math.sqrt(W + L) if W + L else 0.0
    print(f'   [{label}] race-weighted heard gain {gain:+.2f}; race-weighted passes W {W:.2f}, L {L:.2f}, z {zw:+.2f}; cells P {stat["P"]["z"]:+.2f}, N {stat["N"]["z"]:+.2f}, Dp {stat["Dp"]["z"]:+.2f}')
    return gain, zw, stat


new, old = pairs('new'), pairs('jc2')
print(f'new pairs (seeds 4-7, v6 / v6 + C): {len(new)} of 112; JC2 pairs (seeds 0-3, v5 / v5 + C): {len(old)} of 112')
g_new, z_new, s_new = stats(new, 'seeds 4-7')
g_all, z_all, s_all = stats(new + old, 'pooled 0-7')
checks = {
    '112 new complete pairs': len(new) == 112,
    'pooled heard gain >= 8': g_all >= 8,
    'seeds 4-7 heard gain not negative': g_new >= 0,
    'race-weighted passes z > -2 on seeds 4-7': z_new > -2,
    'race-weighted passes z > -2 pooled': z_all > -2,
    'P, N, Dp each z > -2 on seeds 4-7 and pooled': all(s[c]['z'] > -2 for s in (s_new, s_all) for c in WEIGHT),
}
for k, v in checks.items():
    print(f'   {"pass" if v else "FAIL"}  {k}')
print(f'REGISTERED RULE: C {"ENTERS v6 (v6c is the candidate)" if all(checks.values()) else "STAYS OUT (v6 is the candidate)"}')
