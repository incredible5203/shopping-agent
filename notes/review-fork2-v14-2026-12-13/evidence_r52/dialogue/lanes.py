"""Per (run, item): the order in which labels were first listed for that item (the visible lane), the lane rank of
each held-back point, and the paired comparison train vs sasu_v8 per (task, item, held point).
Usage: python3 -I -B lanes.py ANN_PKL"""
import sys, collections, pickle, math
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))

def sign_p(a, b):
    n = a + b
    k = min(a, b)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

def lane(r):
    out = collections.OrderedDict()
    for mi, m in enumerate(r['msgs']):
        for pi, p in enumerate(m['props']):
            out.setdefault(p, (mi, pi))
    return out

for r in runs:
    r['lane'] = lane(r)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)

def rank_of(r, p):
    keys = list(r['lane'])
    return keys.index(p) if p in r['lane'] else None

for wp in ('w-8e8a', 'w-0a1d', 'w-b8a5', ''):
    rows = collections.Counter()
    hist = {a: collections.Counter() for a in ('train', 'sasu_v8', 'Curlew2')}
    heard_by_rank = {a: collections.defaultdict(lambda: [0, 0]) for a in hist}
    for t, g in by.items():
        if not g[0]['world'].startswith(wp):
            continue
        held = g[0]['held2']
        for p in held:
            for a in hist:
                for r in g:
                    if r['agent'] != a:
                        continue
                    k = rank_of(r, p)
                    key = 'never' if k is None else (str(k) if k < 4 else '4+')
                    hist[a][key] += 1
                    heard_by_rank[a][key][1] += 1
                    heard_by_rank[a][key][0] += p in r['heard2']
            # paired on shared validator: train vs sasu lane rank of the held point
            A = [r for r in g if r['agent'] == 'train' and r['validator'].startswith('5FRa6j')]
            B = [r for r in g if r['agent'] == 'sasu_v8' and r['validator'].startswith('5FRa6j')]
            if A and B:
                ka, kb = rank_of(A[0], p), rank_of(B[0], p)
                ka = 99 if ka is None else ka
                kb = 99 if kb is None else kb
                rows['train earlier' if ka < kb else 'sasu earlier' if kb < ka else 'same rank'] += 1
    print('==', wp or 'ALL', '(held-back point x run): lane rank where the point was first listed (0 = first label the run listed overall)')
    for a in hist:
        n = sum(hist[a].values())
        print(f'  {a:8s} n={n:3d} ' + ' '.join(f'{k}:{hist[a][k]:3d}(heard {heard_by_rank[a][k][0]})' for k in ('0', '1', '2', '3', '4+', 'never')))
    print(f'  shared validator 5FRa6j, per (task, held point): {dict(rows)}  sign p={sign_p(rows["train earlier"], rows["sasu earlier"]):.3f}')
