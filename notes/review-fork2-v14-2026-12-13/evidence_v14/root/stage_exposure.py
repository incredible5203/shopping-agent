"""Per stage: how many v14 departure items were present (in any form) in each race entrant: v0 (race 50), v8 (race 51), v13 (race 52)."""
import json, collections
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/root/out/'
S = json.load(open(OUT + 'stage_map.json')); prov = json.load(open(OUT + 'provenance.json')); inv = json.load(open(OUT + 'inventory_v14.json'))
names = [r['func'] for r in inv['funcs'] if r['status'] != 'same'] + ['CONST ' + r['name'] for r in inv['consts']]
c = collections.defaultdict(collections.Counter)
for n in names:
    st = S[n][0]; p = prov.get(n, {}); has = {v: p.get(v) in ('=', '~') for v in ('v0', 'v8', 'v13')}
    c[st]['items'] += 1
    for v in has: c[st][v] += has[v]
for s, x in c.items(): print(f"{s:24} items {x['items']:3}  v0 {x['v0']:3}  v8 {x['v8']:3}  v13 {x['v13']:3}")
print('TOTAL', sum(x['items'] for x in c.values()), 'v0', sum(x['v0'] for x in c.values()), 'v8', sum(x['v8'] for x in c.values()), 'v13', sum(x['v13'] for x in c.values()))
