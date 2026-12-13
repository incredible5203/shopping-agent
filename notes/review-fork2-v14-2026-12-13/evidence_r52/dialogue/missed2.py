"""missed.py by world, with the lost-slot class refined: a run that spent an interview slot on a non-property
message or left one unsent, where the held point was never listed or was left after a pacing reply.
Usage: python3 -I -B missed2.py ANN_PKL"""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)

def reason(r, p):
    nq = sum(1 for m in r['msgs'] if m['props'])
    lost = nq < budget[r['world']]
    listed = [(i, m['props'].index(p), m) for i, m in enumerate(r['msgs']) if p in m['props']]
    if not listed:
        return 'slot lost: never listed' if lost else 'never listed (full budget)'
    first = [m for _, pos, m in listed if pos == 0]
    if not first:
        return 'listed only after position 0'
    if first[-1]['cls2'] == 'pacing' and lost:
        return 'slot lost: listed first, pacing, no re-ask'
    return 'listed first, reply ' + first[-1]['cls2']

for vp in ('5FRa6j', ''):
    for A, B in (('train', 'sasu_v8'), ('sasu_v8', 'train')):
        c = collections.defaultdict(collections.Counter)
        for t, g in by.items():
            ga = [r for r in g if r['agent'] == A and r['validator'].startswith(vp)]
            gb = [r for r in g if r['agent'] == B and r['validator'].startswith(vp)]
            for p in g[0]['held2']:
                if not any(p in r['heard2'] for r in gb):
                    continue
                for r in ga:
                    if p not in r['heard2']:
                        c[r['world'][:6]][reason(r, p)] += 1
                        c['ALL'][reason(r, p)] += 1
        print(f'== {A} missed a point some {B} run heard, validator {vp or "both"}')
        for w in sorted(c):
            print(f'   {w:6s} {sum(c[w].values()):3d}: ' + '; '.join(f'{k} {v}' for k, v in c[w].most_common()))
