"""Confusion tables for practice_veto.py output. Usage: python3 -I summarize_practice.py practice_<source>.pkl [detail]"""
import sys
sys.dont_write_bytecode = True
import pickle, collections, json

out = pickle.load(open(sys.argv[1], 'rb'))
DETAIL = len(sys.argv) > 2


def grp(r, key='hold'):
    if not r['owners']:
        return 'not owned'
    ruled = r[key]
    if not ruled:
        return 'not ruled'
    c = r['clause'][0][0] if key == 'hold' else r['clause'][0][0]
    return 'key-absent' if c.startswith('KEY-ABSENT') else 'own-value' if c.startswith('OWN-VALUE') else 'other:' + c


def cls(r):
    if r['class'] == 'S':
        return 'accepted (reza), also in lita' if r['in_L'] else 'accepted (reza), not in lita'
    return 'not accepted, in stock and within budget' if r['class'] == 'U-S' else 'not accepted, out of stock or over budget'


T = collections.defaultdict(collections.Counter)
per = []
readings_per_task = collections.Counter(m['task'] for m, _ in out)
for meta, res in sorted(out, key=lambda z: (z[0]['task'], json.dumps(z[0]['musts']))):
    w = 1.0 / readings_per_task[meta['task']]
    c = collections.Counter()
    for r in res:
        T[cls(r)][grp(r)] += w
        c[(r['class'], bool(r['hold']))] += 1
    per.append((meta, c))
print('== listings (each task weighted 1, split evenly over its readings), flags read=True')
cols = sorted({k for v in T.values() for k in v})
for a in sorted(T):
    print('  %-44s' % a, ' | '.join('%s: %s' % (k, round(T[a][k], 2)) for k in cols if T[a][k]), '| total', round(sum(T[a].values()), 2))

print('\n== per task and reading: S ruled / S | (U-S) ruled / (U-S) | swap pick (cheapest-first proven affordable)')
for meta, c in per:
    s_r, s_n = c[('S', True)], c[('S', True)] + c[('S', False)]
    u_r, u_n = c[('U-S', True)], c[('U-S', True)] + c[('U-S', False)]
    p = meta['picks']
    print('  %s %-62s owners-ok=%s | S %d/%d | U-S %d/%d | out ruled %d/%d | proven %s first %s | tele %s' % (
        meta['task'], json.dumps(meta['musts'])[:62], meta['cat_key'], s_r, s_n, u_r, u_n, c[('out', True)], c[('out', True)] + c[('out', False)],
        p.get('n_proven_affordable'), p.get('first_class'), meta['tele']))

if DETAIL:
    print('\n== false vetoes (S listings ruled), clause and reason')
    for meta, res in out:
        for r in res:
            if r['class'] == 'S' and r['hold']:
                print('  ', meta['task'], r['listing'], 'L' if r['in_L'] else '-', r['clause'][0][0], '|', r['clause'][0][1][:60])

# outcome of the hold path for every ruled listing: code swap to the first proven affordable listing (not the line),
# else hold note then decline. Listing counts; each task's readings split evenly.
print('\n== hold-path outcome of ruled listings (listing counts, each reading weighted 1/readings of its task)')
O = collections.Counter()
for meta, res in out:
    w = 1.0 / readings_per_task[meta['task']]
    S = {r['listing'] for r in res if r['class'] == 'S'}
    L = {r['listing'] for r in res if r['in_L']}
    ranked = meta['picks'].get('proven_affordable') or []
    for r in res:
        if not r['hold'] or r['class'] == 'out':
            continue
        pick = next((i for i in ranked if i != r['listing']), None)
        dest = ('swap, but a decline is right' if meta['tele'] else 'swap to accepted (lita)' if pick in L else 'swap to reza only (fails a held-back need)' if pick in S else 'swap to not accepted') if pick else \
               ('hold, then decline (decline is right)' if meta['tele'] else 'hold, then decline (decline is wrong)')
        O[('accepted' if r['class'] == 'S' else 'not accepted', dest)] += w
for k in sorted(O):
    print('  ', k, round(O[k], 2))
