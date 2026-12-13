import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""What each agent's next question looks like after each reply class (width, new properties, reply it got), and
question width by message index.
Usage: python3 -I -B after_reply.py RUNS.pkl [...]"""
import collections
from common import *
from stack_order import ordered
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for a in AG:
        nxt = collections.defaultdict(lambda: collections.Counter())
        width = collections.defaultdict(list)
        for r in runs:
            if r['agent'] != a: continue
            qs = [ordered(m) for m, _ in r['pairs']]
            for i, q in enumerate(qs):
                if q: width[i].append(len(q))
            named = set()
            for i in range(len(qs) - 1):
                named |= set(qs[i])
                c = nxt[r['classes'][i]]
                q2 = qs[i + 1]
                c['n'] += 1; c['width'] += len(q2); c['new'] += len(set(q2) - named)
                c['next=' + r['classes'][i + 1]] += 1
        print(f'  {a}: question width by message index ' + ', '.join(f'#{i + 1} {sum(v) / len(v):.2f} (n={len(v)})' for i, v in sorted(width.items()) if len(v) > 5))
        for k, c in sorted(nxt.items(), key=lambda kv: -kv[1]['n']):
            n = c['n']
            if n < 5: continue
            print(f'     after {k:15s} n={n:4d} next width {c["width"] / n:.2f}, new properties {c["new"] / n:.2f}; next reply: ' + ', '.join(f'{x[5:]} {v / n:.0%}' for x, v in c.most_common() if x.startswith('next=')))
