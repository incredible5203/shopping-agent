"""Where the held-back (item, property) subject sits in each agent's FIRST question about an item (several-item tasks,
items the shopper names for some held-back property): position 1, a later position, or not named."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
import subjects as SB

for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    cats = SB.task_cats(d)
    out = collections.defaultdict(collections.Counter)
    for r in d['runs']:
        t = r['task']
        if d['shape'][t] <= 1 or not cats[t]:
            continue
        holders = {}
        for p, words in cats[t].items():
            holders[p] = words
        seen_items = []
        for x in r['msgs']:
            q = SB.parse_q(x['m'])
            if not q:
                continue
            props, item = q
            if not item:
                continue
            # which held-back properties belong to this item (category words overlap)?
            mine = {p for p, w in holders.items() if item & w}
            if not mine:
                continue      # an item with no held-back property, or one the shopper names differently
            key = frozenset(item)
            if any(key == k for k in seen_items):
                continue
            seen_items.append(key)
            pos = [i for i, p in enumerate(props) if p in mine]
            w = len(props)
            out[r['agent']][('w1' if w == 1 else 'w2' if w == 2 else 'w3+', 'pos1' if pos and pos[0] == 0 else 'later' if pos else 'not named')] += 1
    print(f'== race {race}: first question about an item that holds a held-back property (item matched by category words)')
    for a in sorted(out, key=lambda a: a):
        c = out[a]; n = sum(c.values())
        if a not in ('train', 'Star', 'sasu_v8', 'ORO8', 'GLORY', 'MAGIC', 'Curlew2', 'Heron'):
            continue
        p1 = sum(v for k, v in c.items() if k[1] == 'pos1') / n
        pl = sum(v for k, v in c.items() if k[1] == 'later') / n
        print(f'   {a:8s} n={n:3d}  subject first {p1:.0%}  subject later {pl:.0%}  not named {1-p1-pl:.0%}   ' +
              ', '.join(f'{k[0]}/{k[1]} {v}' for k, v in sorted(c.items())))
