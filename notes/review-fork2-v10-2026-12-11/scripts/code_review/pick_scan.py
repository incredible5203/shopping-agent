"""F8: shopper_pick's 'names one listing' test (>=2 title words unique among the item's read listings, or the id)
against the qualifying shoppers' replies (generic no-preference lines and hidden-need reveals), with random read sets."""
import gzip, json, collections, random, runpy
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
m, _ = LIB['load'](ROOT + '/forks/fork_2/agent_v10.py')
W = m._words
cat = {}
by_aisle = collections.defaultdict(list)
with gzip.open(ROOT + '/notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as f:
    for line in f:
        r = json.loads(line); row = r.get('row') or {}
        a = row.get('aisle_name') or (r.get('detail') or {}).get('aisle_name')
        cat[r['id']] = (a, row.get('name') or (r.get('detail') or {}).get('name') or '')
        if a: by_aisle[a].append(r['id'])
tasks = json.load(gzip.open(ROOT + '/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
random.seed(3)
tot = collections.Counter(); ex = []
for tid, t in tasks.items():
    aisles = collections.Counter(cat[p][0] for key in (t['labels'].get('orders') or {}) for p, _ in json.loads(key) if p in cat)
    if not aisles: continue
    aisle = aisles.most_common(1)[0][0]
    pool = by_aisle[aisle]
    replies = list(t['shopper'].get('generic') or []) + [r for h in t['hidden_needs'] for r in (h.get('reveals') or {})]
    for n in (3, 6, 10):
        for _ in range(60):
            ids = random.sample(pool, min(n, len(pool)))
            titles = {i: {w for w in W(cat[i][1]).split() if len(w) >= 3} for i in ids}
            for reply in replies:
                heard = set(W(reply).split())
                named = [i for i in ids if len((titles[i] - set().union(*(titles[j] for j in ids if j != i))) & heard) >= 2]
                kind = 'generic' if reply in (t['shopper'].get('generic') or []) else 'reveal'
                tot[(n, kind, 'trials')] += 1
                if len(named) == 1:
                    tot[(n, kind, 'one named')] += 1
                    if len(ex) < 14 and (kind == 'generic' or len(ex) < 2): ex.append((tid, reply, cat[named[0]][1][:90]))
for n in (3, 6, 10):
    for kind in ('generic', 'reveal'):
        print(f'read {n:2d} {kind:8s}: one listing "named" in {tot[(n, kind, "one named")]} of {tot[(n, kind, "trials")]} replies')
for e in ex: print('  ', e)
