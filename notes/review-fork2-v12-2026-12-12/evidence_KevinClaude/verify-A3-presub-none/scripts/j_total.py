import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/finalcart.py').read())
def total(e, c):
    pr = {i: (e['listings'].get(i) or {}).get('price') for i in c}
    # prefer the last cart view price
    for s in e['steps']:
        if s['role'] == 'cartview' or s['tool'] == 'HoldSelection':
            p = parse_view(s['tool'], s['obs'])
            if p:
                for i, q, x in p[0]:
                    if i in pr and x is not None: pr[i] = x
    if any(v is None for v in pr.values()): return None
    return sum(q * pr[i] for i, q in c.items())
tot = {}
for idx, e in enumerate(D['rows']):
    if e['term'] == 'placed_order':
        c, u, b = track(e)
        if c:
            t = total(e, c)
            if t is not None: tot[idx] = t
passmax = collections.defaultdict(float)
for idx, t in tot.items():
    e = D['rows'][idx]
    if e['passed']: passmax[(e['race'], e['task'])] = max(passmax[(e['race'], e['task'])], t)
res = collections.Counter(); ex = []
for idx, t in tot.items():
    e = D['rows'][idx]
    m = passmax.get((e['race'], e['task']))
    if not m: continue
    res[(e['race'], e['grp'], 'with_ref')] += 1
    if t > 1.5 * m:
        res[(e['race'], e['grp'], 'total_over_1.5x_max_pass')] += 1
        res[(e['race'], e['grp'], 'total_over_1.5x_max_pass_passed')] += e['passed']
        if e['grp'] != 'field': ex.append((e['race'], e['grp'], e['task'], (e['val'] or '')[:8], e['cat'], t, m))
    if t > 10 * m:
        res[(e['race'], e['grp'], 'total_over_10x_max_pass')] += 1
for k, v in sorted(res.items()): print(k, v)
for x in ex: print('EX', x)
