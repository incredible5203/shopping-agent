"""Item-count band per task from my cart reconstruction: max lines over passed placed orders; else median over placed orders.
Compare with round-1 rc4-alt items."""
import pickle, os, collections, statistics, json
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'ep.pkl'), 'rb'))
band = {}
for rn in (49, 50):
    T = collections.defaultdict(list)
    for e in E:
        if e['race'] == rn: T[e['task']].append(e)
    b = {}
    src = collections.Counter()
    for t, es in T.items():
        pp = [e['cart'] for e in es if e['passed'] and e['term'] == 'placed_order']
        po = [e['cart'] for e in es if e['term'] == 'placed_order']
        if pp:
            n = max(pp); src['passed'] += 1
            # consistency among passed
            if len(set(pp)) > 1: src['passed-inconsistent'] += 1
        elif po:
            n = statistics.median(po); src['median-placed'] += 1
        else:
            n = None; src['none'] += 1
        b[t] = n
    band[rn] = b
    cnt = collections.Counter('unknown' if n is None else ('single' if n == 1 else 'multi') for n in b.values())
    print(rn, dict(cnt), dict(src))
    # passed-declined tasks?
    dec = collections.Counter(t for e in E if e['race']==rn and e['passed'] and e['term']!='placed_order' for t in [e['task']])
    print('  tasks with passed non-order episodes:', len(dec))
    try:
        r1 = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc4-alt/r{rn}.pkl', 'rb'))['items']
        f = lambda n: 'unknown' if n is None else ('single' if n == 1 else 'multi')
        dis = [(t, b[t], r1.get(t)) for t in b if f(b[t]) != f(r1.get(t))]
        print('  disagreements with round-1 band:', len(dis), dis[:10])
        exact = sum(1 for t in b if b[t] == r1.get(t)); print('  exact item-count agreement', exact, '/', len(b))
    except Exception as ex:
        print('  r1 compare failed', ex)
json.dump({str(k): v for k, v in band.items()}, open(os.path.join(HERE, 'band.json'), 'w'))
