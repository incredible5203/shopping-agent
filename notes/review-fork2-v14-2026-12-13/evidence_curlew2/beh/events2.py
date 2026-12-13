import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""One-item runs with a world note: event kind x outcome per agent; and the heard/dialogue state of failed event runs.
Usage: python3 -I -B events2.py RUNS.pkl [...]"""
import collections
from common import *
from events import first_event, E
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for a in AG:
        c = collections.defaultdict(collections.Counter)
        for r in runs:
            if r['agent'] != a or shape[r['task']] != 'one': continue
            e = first_event(r)
            if not e: continue
            kind = e[1]
            th = held[r['task']]
            dlg = 'no held' if not th else 'heard all' if th <= r['heard'] else 'missed held'
            c[kind][r['category'] + ('' if r['placed'] else ' (declined)')] += 1
            c['ALL by dialogue'][dlg + ': ' + r['category']] += 1
        print(f'  {a}')
        for k, v in sorted(c.items()):
            n = sum(v.values())
            print(f'     {k:22s} n={n:3d} ' + ', '.join(f'{x} {y}' for x, y in v.most_common()))
