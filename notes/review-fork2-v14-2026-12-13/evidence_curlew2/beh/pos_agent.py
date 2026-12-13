import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Per agent: questions naming a held-back property; where the first held-back property sits (1st / 2nd-3rd / 4th+);
the share that drew a stated requirement, by position and shape.
Usage: python3 -I -B pos_agent.py RUNS.pkl [...]"""
import collections
from common import *
from stack_order import ordered
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for part in ('one', 'several'):
        for a in AG:
            c = collections.Counter()
            for r in runs:
                if r['agent'] != a or shape[r['task']] != part: continue
                th = held[r['task']]
                for (m, rep), cls in zip(r['pairs'], r['classes']):
                    q = ordered(m)
                    idx = [i for i, p in enumerate(q) if p in th]
                    if not idx: continue
                    pos = 'first' if idx[0] == 0 else '2-3' if idx[0] <= 2 else '4+'
                    c[pos] += 1; c[pos + ' req'] += cls == 'requirement'; c['n'] += 1; c['req'] += cls == 'requirement'
            print(f'  {part:7s} {a:8s} questions naming a held-back property {c["n"]:3d} (requirement {c["req"] / max(1, c["n"]):.0%}); ' + ', '.join(f'at {p}: {c[p]} ({c[p] / max(1, c["n"]):.0%}) -> req {c[p + " req"] / max(1, c[p]):.0%}' for p in ('first', '2-3', '4+')))
