"""On the replica's one-item tasks that hold a need back: how often each group of runs named the held-back
property in its first message and in any message. The held-back property is read from the replica's own task data
(the hidden need's reveal sentence), so no inference is needed.

usage: python3 -I -B replica_named.py GROUP_LABEL=RUN[,RUN...] [GROUP_LABEL=RUN[,RUN...] ...]
       (RUN: a run folder CELL-ARM-sSEED of a one-item cell)
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

STORE = RW.Store.get()
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def held_names(task):
    out = []
    for need in STORE.tasks[task].get('hidden_needs') or []:
        text = norm(need.get('reveal') or '')
        m = re.search(r'(?:comes to|under|for|keep|on|that|answer on|firm on|as far as) ([a-z ]+?) (?:is|should|stays|locked|coming|i ll|that s|so|when|except|because)', text)
        if m:
            out.append(m.group(1).strip())
    return out


groups = {}
for spec in sys.argv[1:]:
    label, runs = spec.split('=', 1)
    groups[label] = [r for pattern in runs.split(',') for r in glob.glob(pattern)]
tasks = sorted({t for runs in groups.values() for run in runs for t in (json.loads(l)['task'] for l in open(os.path.join(run, 'episodes.jsonl'))) if STORE.tasks[t].get('hidden_needs')})
print('task           held back                      ' + '   '.join(f'{g}: named first / named at all / runs' for g in groups))
for t in tasks:
    names = held_names(t)
    cells = []
    for g, runs in groups.items():
        first = anywhere = n = 0
        for run in runs:
            f = glob.glob(os.path.join(run, 'worlds', f'*-{t}.json'))
            if not f:
                continue
            msgs = [norm(m) for m in json.load(open(f[0])).get('messages') or []]
            n += 1
            first += bool(msgs) and any(x in msgs[0] for x in names)
            anywhere += any(x in m for m in msgs for x in names)
        cells.append(f'{first:2d} / {anywhere:2d} / {n:2d}')
    print(f"{t}   {', '.join(names)[:30]:30s} " + '            '.join(cells))
