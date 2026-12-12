import json, collections
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
S = json.load(open(W + 'late_src.json')); V = json.load(open(W + 'late_v12.json')); E = json.load(open(W + 'late_v8.json'))
key = lambda r: (r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'])
Si = {key(r): r for r in S}; Vi = {key(r): r for r in V}; Ei = {key(r): r for r in E}
def dec(r):
    t = [x for x in r['trace'] if x in ('late_ask', 'held_kept', 'held_unspent')]
    return t[0] if t else 'none'
c = collections.Counter()
for k in Vi:
    c[(k[0], k[2], dec(Ei[k]), dec(Vi[k]), dec(Si[k]))] += 1
for r, n in sorted(c.items()):
    print(r, n)
# where srcequiv and v12 differ in decision
d = collections.Counter((k[0], k[1], k[2], k[3], dec(Vi[k]), dec(Si[k])) for k in Vi if dec(Vi[k]) != dec(Si[k]))
print('v12 vs srcequiv decision differences:')
for r, n in sorted(d.items()): print('  ', r, n)
print('reserve/held in srcequiv for choose+approval limit 4:', {(r['reserve']) for r in S if r['process']=='choose+approval' and r['limit']==4}, 'v12:', {(r['reserve']) for r in V if r['process']=='choose+approval' and r['limit']==4})
