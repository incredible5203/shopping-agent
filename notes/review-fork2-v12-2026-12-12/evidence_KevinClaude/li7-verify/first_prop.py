# Independent recomputation: first property asked per item, agreement between two runs on the same task.
# Parser: "What A, B or C would you like for the ITEM?" (both agents use this template); other forms are skipped.
import pickle, re, collections, itertools, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
res = pickle.load(open(os.path.join(HERE, 'runs.pkl'), 'rb'))
OUTAGE = {'r51': ('train', '5E2LP6En')}
Q = re.compile(r"\bwhat (.+?) would you (?:like|prefer|want)(?: for| on| in)? (?:the |your |a )?(.+?)\?", re.I)
def norm_prop(p):
    p = p.lower().strip().replace('colour', 'color')
    p = re.sub(r'[^a-z0-9 ]+', ' ', p)
    p = re.sub(r'\s+', ' ', p).strip()
    return re.sub(r'(?<=[a-z]{3})s\b', '', p)
def item_key(name):
    w = re.sub(r'[^a-z ]+', ' ', name.lower()).split()
    return re.sub(r'(?<=[a-z]{3})(?:es|s)$', '', w[-1]) if w else None
def per_item(run):
    firsts, order = {}, []
    for _, text, _ in run['msgs']:
        for m in Q.finditer(text):
            props = [norm_prop(x) for x in re.split(r',\s*|\s+or\s+|\s+and\s+', m.group(1)) if x.strip()]
            props = [p for p in props if p]
            key = item_key(m.group(2))
            if not key or not props:
                continue
            if key not in firsts:
                firsts[key] = props
                order.append(key)
    return firsts, order
for race in ('r50', 'r51'):
    runs = res[race]
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    stats = collections.defaultdict(collections.Counter)
    parsed = collections.Counter()
    for t, g in by.items():
        lanes = {}
        for r in g:
            lanes[(r['agent'], r['validator'][:8])] = per_item(r)
            parsed['runs'] += 1
            parsed['runs with a parsed question'] += bool(lanes[(r['agent'], r['validator'][:8])][0])
        keys_all = set(k for (f, o) in lanes.values() for k in f)
        shape = 'several' if len(keys_all) >= 2 else 'one'
        for a, b in itertools.combinations(sorted(lanes), 2):
            kind = 'x' if a[0] != b[0] else 'same:' + a[0]
            if OUTAGE.get(race) in (a, b):
                kind += ' (incl. outage run)'
            fa, fb = lanes[a][0], lanes[b][0]
            for c in set(fa) & set(fb):
                s = stats[(shape, kind)]
                s['items'] += 1
                s['same first'] += fa[c][0] == fb[c][0]
                s['first in other first two'] += fa[c][0] in fb[c][:2]
    print('==', race, dict(parsed))
    for key in sorted(stats):
        s = stats[key]
        print(f"   {key[0]:8s} {key[1]:32s} items {s['items']:4d}  same first {s['same first']/max(1,s['items']):6.1%}  first in other's first two {s['first in other first two']/max(1,s['items']):6.1%}")
