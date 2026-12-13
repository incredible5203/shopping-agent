import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
import collections, sys
from common import *
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for part in ('one', 'several'):
        for a in AG:
            c = collections.Counter()
            for r in runs:
                if r['agent'] != a or shape[r['task']] != part: continue
                th = held[r['task']]
                st = 'no held known' if not th else ('heard all held' if th <= r['heard'] else 'missed held')
                c[(st, r['category'] if r['placed'] else 'DECLINED:' + r['category'])] += 1
            tot = collections.Counter()
            for (st, cat), n in c.items(): tot[st] += n
            print(f'  {part:7s} {a:8s} ' + ' || '.join(f'{st} {tot[st]}: ' + ', '.join(f'{cat} {n}' for (s2, cat), n in sorted(c.items(), key=lambda kv: -kv[1]) if s2 == st) for st in ('heard all held', 'missed held', 'no held known')))
