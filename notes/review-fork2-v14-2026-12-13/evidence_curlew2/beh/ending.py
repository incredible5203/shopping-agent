import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Endings by task class: tasks some run (any agent) passed by ordering; tasks passed only by declining; tasks no run
passed. Per agent and shape: declines and orders in each class and their outcomes. Also, on tasks where another agent
declined wrongly, what Curlew2 did.
Usage: python3 -I -B ending.py RUNS.pkl [...]"""
import collections
from common import *
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    cls = {}
    for t, g in by_task.items():
        if any(r['passed'] and r['placed'] for r in g): cls[t] = 'passed by ordering'
        elif any(r['passed'] for r in g): cls[t] = 'passed only by declining'
        else: cls[t] = 'no run passed'
    print('  task classes', collections.Counter((shape[t], c) for t, c in cls.items()))
    for part in ('one', 'several'):
        for a in AG:
            c = collections.Counter()
            for r in runs:
                if r['agent'] != a or shape[r['task']] != part: continue
                k = cls[r['task']]
                c[(k, 'declined' if not r['placed'] else 'ordered')] += 1
                c[(k, 'declined' if not r['placed'] else 'ordered', 'pass')] += r['passed']
            print(f'  {part:7s} {a:8s} ' + ' | '.join(f'{k}: decl {c[(k, "declined")]} (pass {c[(k, "declined", "pass")]}), ord {c[(k, "ordered")]} (pass {c[(k, "ordered", "pass")]})' for k in ('passed by ordering', 'passed only by declining', 'no run passed')))
    for other in ('sasu_v8', 'train'):
        out = collections.Counter()
        for t, g in by_task.items():
            if cls[t] != 'passed by ordering': continue
            o = [r for r in g if r['agent'] == other and not r['placed']]
            if not o: continue
            for r in g:
                if r['agent'] == 'Curlew2':
                    out[('declined' if not r['placed'] else 'ordered', r['category'])] += 1
        print(f'  Curlew2 runs on passable tasks where {other} declined at least once: ' + ', '.join(f'{k} {v}' for k, v in out.most_common()))
