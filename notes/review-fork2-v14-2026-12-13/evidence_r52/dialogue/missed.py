"""Why a run missed a held-back point that the other agent's run of the same task heard (both directions).
Classes: lost slot (run sent fewer property questions than the world budget) & never listed; never listed (full
budget); listed after position 0 only; listed first but no requirement reply.
Usage: python3 -I -B missed.py ANN_PKL [validator-prefix]"""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
vp = sys.argv[2] if len(sys.argv) > 2 else ''
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)

def reason(r, p):
    nq = sum(1 for m in r['msgs'] if m['props'])
    listed = [(i, m['props'].index(p), m) for i, m in enumerate(r['msgs']) if p in m['props']]
    if not listed:
        return 'never listed, lost slot' if nq < budget[r['world']] else 'never listed, full budget'
    if all(pos > 0 for _, pos, _ in listed):
        return 'listed only after position 0'
    first = [m for _, pos, m in listed if pos == 0]
    return 'listed first, reply ' + first[0]['cls2']

for A, B in (('train', 'sasu_v8'), ('sasu_v8', 'train'), ('train', 'Curlew2'), ('Curlew2', 'train')):
    c = collections.Counter()
    worlds = collections.Counter()
    for t, g in by.items():
        ga = [r for r in g if r['agent'] == A and r['validator'].startswith(vp)]
        gb = [r for r in g if r['agent'] == B and r['validator'].startswith(vp)]
        if vp == '':
            pass
        for p in g[0]['held2']:
            if not any(p in r['heard2'] for r in gb):
                continue
            for r in ga:
                if p not in r['heard2']:
                    c[reason(r, p)] += 1
                    worlds[r['world'][:6]] += 1
    print(f'{A} missed a held point that some {B} run of the task heard (validator {vp or "both"}): {sum(c.values())}  by world {dict(worlds)}')
    for k, v in c.most_common():
        print(f'    {v:3d} {k}')
