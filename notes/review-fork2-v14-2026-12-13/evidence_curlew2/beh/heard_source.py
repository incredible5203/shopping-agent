import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Where each agent's held-back requirements came from: per stated held-back property (first time heard in the run),
the question that drew it: its width, the property's position, and whether the property had been named in an earlier
question of the run without being stated (a re-ask / carry-over).
Usage: python3 -I -B heard_source.py RUNS.pkl [...]"""
import collections, re
from common import *
from stack_order import ordered
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for a in AG:
        tab = collections.Counter(); first_time = 0
        for r in runs:
            if r['agent'] != a: continue
            th = held[r['task']]; seen_named = set(); got = set()
            for (m, rep), cls, hp in zip(r['pairs'], r['classes'], r['heard_by_msg']):
                q = ordered(m)
                for p in (hp & th) - got:
                    got.add(p)
                    w = len(q)
                    posi = q.index(p) + 1 if p in q else 0
                    tab['width ' + ('0 (not a question form)' if w == 0 else '1' if w == 1 else '2-3' if w <= 3 else '4+')] += 1
                    tab['position ' + ('not named' if posi == 0 else '1' if posi == 1 else '2-3' if posi <= 3 else '4+')] += 1
                    tab['re-asked (named earlier, not stated)' if p in seen_named else 'first time named' if posi else 'not named in the question'] += 1
                    tab['total'] += 1
                seen_named |= set(q)
        n = tab['total']
        print(f'  {a:8s} held-back properties heard {n} :: ' + ', '.join(f'{k} {v}' for k, v in sorted(tab.items()) if k != 'total'))
