import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Field-wide yield of a question by its lead property: re-asked after its earlier stack drew a requirement for another
property ('after requirement'), re-asked after a pool reply (no preference / confused) to its stack ('after pool'), or
fresh. Questions right after a pacing reply are left out. Yield = the reply states a held-back property.
Usage: python3 -I -B reask_kind.py PKL ..."""
import collections
from common import prepare
from stack_order import ordered
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    tab = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        th = held[r['task']]
        if not th:
            continue
        last_ctx, stated = {}, set()
        for i, ((m, rep), cls, hp) in enumerate(zip(r['pairs'], r['classes'], r['heard_by_msg'])):
            q = ordered(m)
            if not q:
                continue
            prev = r['classes'][i - 1] if i > 0 else None
            if i > 0 and prev != 'pacing':
                ctx = last_ctx.get(q[0])
                kind = ('fresh' if ctx is None else ctx) + ' / prev ' + ('requirement' if prev == 'requirement' else 'pool' if prev in ('no preference', 'confused') else 'other')
                for sh in (shape[r['task']], 'all'):
                    c = tab[(sh, kind)]
                    c[0] += 1
                    c[1] += bool(hp & th)
            stated |= hp
            if len(q) >= 2 and cls != 'pacing':
                ctx = 'after requirement' if cls == 'requirement' else 'after pool' if cls in ('no preference', 'confused') else None
                if ctx:
                    for p in q:
                        if p not in hp and p not in stated:
                            last_ctx[p] = ctx
            for p in list(last_ctx):
                if p in stated:
                    del last_ctx[p]
    print('==', path)
    for sh in ('one', 'several', 'all'):
        print(f'  {sh:8s}\n      ' + '\n      '.join(f'{k} n={tab[(sh, k)][0]:5d} yield {tab[(sh, k)][1] / max(tab[(sh, k)][0], 1):5.1%}' for k in sorted({kk for (s2, kk) in tab if s2 == sh})))
