import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""One-item runs that missed no known held-back property (heard all, or none known): pass rate with and without a world
note, per agent; and the labels of the failures.
Usage: python3 -I -B ev_cond.py RUNS.pkl [...]"""
import collections
from common import *
from events import first_event
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for a in AG:
        out = {}
        for has in (True, False):
            g = [r for r in runs if r['agent'] == a and shape[r['task']] == 'one' and held[r['task']] <= r['heard'] and bool(first_event(r)) == has]
            fails = collections.Counter(r['category'] + ('' if r['placed'] else '/declined') for r in g if not r['passed'])
            out[has] = f'{sum(r["passed"] for r in g)}/{len(g)} ({sum(r["passed"] for r in g) / max(1, len(g)):.0%}) fails {dict(fails)}'
        print(f'  {a:8s} with a note: {out[True]} | without: {out[False]}')
