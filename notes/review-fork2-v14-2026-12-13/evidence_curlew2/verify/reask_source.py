"""Held-back properties heard through a re-ask, split by WHY the property was re-askable: the reply class of the most
recent earlier question that named it (same item) without it being stated. 'held back' = stated in >=2 runs of the task
among the runs in the pickle. Usage: python3 -I -B reask_source.py PKL"""
import re, sys, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
from carry import prep, ordered
FOR = re.compile(r'would you like for (?:the |your )?(.+?)\?', re.I)
def item_of(m):
    x = FOR.search(m); return x.group(1).strip().lower() if x else None
runs, by, shape = prep(sys.argv[1])
held = {}
for t, g in by.items():
    c = collections.Counter(p for r in g for h in r['hp'] for p in set().union(*([h] if h else [set()])))
    held[t] = {p for p, n in c.items() if n >= 2}
tab = collections.defaultdict(collections.Counter)
for r in runs:
    th = held[r['task']]; last = {}; got = set()
    for i, (m, rep) in enumerate(r['pairs']):
        q = ordered(m); it = item_of(m); hp = r['hp'][i]
        for p in (hp & th) - got:
            got.add(p)
            why = last.get((it, p))
            tab[r['agent']]['total'] += 1
            tab[r['agent']]['re-ask after ' + why if why else ('first time' if p in q else 'not named')] += 1
        cls = r['cls'][i]
        c = 'requirement' if cls == 'requirement' else 'pool' if cls in ('no preference', 'confused') else 'pacing' if cls == 'pacing' else 'other'
        for p in q:
            if p not in hp: last[(it, p)] = c + (' (stack)' if len(q) > 1 else ' (single)')
print('==', sys.argv[1])
for a in ('Curlew2', 'sasu_v8', 'train'):
    print(f"  {a:8s} " + ', '.join(f"{k} {v}" for k, v in sorted(tab[a].items())))
