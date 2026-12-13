import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Yield of a question by what it leads with: a property named earlier in the run and not stated (re-ask lead), or
a property never named before (fresh lead). Yield = the reply states a held-back property. Field-wide and per agent,
by task shape. Also: questions whose re-asked property sits after the lead. Usage: python3 -I -B reask_yield.py PKL ..."""
import collections
from common import prepare
from stack_order import ordered
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    tab = collections.defaultdict(lambda: [0, 0, 0])
    for r in runs:
        th = held[r['task']]
        if not th:
            continue
        named_unstated, stated = [], set()
        for i, ((m, rep), cls, hp) in enumerate(zip(r['pairs'], r['classes'], r['heard_by_msg'])):
            q = ordered(m)
            if not q:
                continue
            prev = r['classes'][i - 1] if i > 0 else None
            if i > 0 and prev in ('requirement', 'no preference', 'confused', 'generic other'):
                lead = 're-ask lead' if q[0] in named_unstated else 'fresh lead'
                for who in ('field', r['agent']):
                    for sh in (shape[r['task']], 'all'):
                        c = tab[(who, sh, lead)]
                        c[0] += 1
                        c[1] += bool(hp & th)
                        c[2] += cls == 'pacing'
            stated |= {p for p in hp}
            for p in q:
                if p not in hp and p not in named_unstated:
                    named_unstated.append(p)
            named_unstated = [p for p in named_unstated if p not in stated]
    print('== (previous reply not pacing)', path)
    for who in ('field', 'Curlew2', 'sasu_v8', 'train'):
        for sh in ('one', 'several', 'all'):
            row = []
            for lead in ('re-ask lead', 'fresh lead'):
                n, h, pc = tab[(who, sh, lead)]
                row.append(f'{lead} n={n:5d} held-back stated {h / max(n, 1):5.1%} pacing {pc / max(n, 1):4.0%}')
            print(f'  {who:8s} {sh:8s} ' + ' | '.join(row))
