"""How far each fork_2 version's decision surface has grown beyond its source, and how often the added parts act.

1. **Static.** Every trace kind an agent can record (`'kind': '...'` in its source), for the source `sasu_v8`
   (`forks/fork_2/control/agent_v8.py`, read as text, never run) and for fork_2 v0, v8 and v11. A kind the source
   does not have marks a decision point the fork added. The kinds whose names say they stop, hold, refuse, swap or
   rebuild a purchase are counted separately.
2. **Dynamic.** Over the recorded paid runs of one fork version on the replica (its event files), the share of
   episodes in which at least one added kind fired, and the verdicts of those episodes against the rest.

Usage: python3 -I decision_surface.py REPO_ROOT
"""
import glob
import json
import os
import re
import sys
from collections import Counter

root = sys.argv[1]
SRC = os.path.join(root, 'forks/fork_2/control/agent_v8.py')
VERSIONS = {'v0': 'agent_v0.py', 'v8': 'agent_v8.py', 'v11': 'agent_v11.py'}
ACTING = re.compile(r'hold|held|refus|declin|swap|rebuil|ruled|veto|stand|invalid|mend|stray|silent|proven_order|forced|late_|review_|gate|unproven|drop|pick|choice|reask|defer|approval|block|stop', re.I)


def kinds(path):
    return set(re.findall(r"""['"]kind['"]\s*:\s*['"]([a-z_]+)['"]""", open(path).read()))


src = kinds(SRC)
print(f'source sasu_v8: {len(src)} trace kinds')
added = {}
for v, f in VERSIONS.items():
    k = kinds(os.path.join(root, 'forks/fork_2', f))
    added[v] = k - src
    acting = sorted(x for x in added[v] if ACTING.search(x))
    print(f'{v}: {len(k)} kinds; {len(added[v])} not in the source, {len(acting)} of them on stopping, holding, swapping or ending')
print('v11 acting kinds not in the source:', ', '.join(sorted(x for x in added['v11'] if ACTING.search(x))))


def run_rows(pattern, version_kinds):
    out = Counter()
    for run in sorted(glob.glob(os.path.join(root, 'forks/fork_2/eval', pattern))):
        if not os.path.exists(run + '/episodes.jsonl'):
            continue
        verdicts = {}
        for line in open(run + '/episodes.jsonl'):
            r = json.loads(line)
            verdicts[(r['slot'], r['task'])] = (r.get('verdict') or {}).get('category') or ('declined' if not r.get('orders') else 'none')
        for p in glob.glob(run + '/events/*.json'):
            slot, task = os.path.basename(p)[:-5].split('-', 1)
            try:
                evs = json.load(open(p))
            except Exception:
                continue
            fired = {e.get('kind') for e in evs if isinstance(e, dict)} & version_kinds
            acting = {x for x in fired if ACTING.search(x)}
            v = verdicts.get((slot, task), 'none')
            out['episodes'] += 1
            out[f'touched:{bool(acting)}'] += 1
            out[f'touched:{bool(acting)}:{v}'] += 1
            for x in acting:
                out['kind:' + x] += 1
    return out


for v, pattern in (('v8', 'run5[03]-f2v[89]*-subject-replica'), ('v8', 'run48-f2v8-replica'), ('v11', 'run62-f2v11-subject-replica'), ('v11', 'run63-f2v11-basket4-subject')):
    c = run_rows(pattern, added[v])
    n = c['episodes']
    if not n:
        continue
    t, u = c['touched:True'], c['touched:False']
    corr_t = c['touched:True:correct']
    corr_u = c['touched:False:correct']
    print(f'\n{v} runs {pattern}: {n} episodes; an added acting kind fired in {t} ({100 * t / n:.0f}%)')
    print(f'   correct where it fired {corr_t}/{t}, elsewhere {corr_u}/{u}')
    print('   most frequent:', ', '.join(f'{k[5:]} {c[k]}' for k in sorted((k for k in c if k.startswith('kind:')), key=lambda k: -c[k])[:12]))
