import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-gatechk')
import json, pickle, collections, rp
from clause import clause
STATE = 'not read, not priced or not on the shelf'
NE = {r: pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay/needs%d.pkl' % r, 'rb')) for r in (49, 50)}
R = [json.loads(l) for l in open('replay.jsonl')]
eps = {r: {e['eid']: e for e in pickle.load(open('eps%d.pkl' % r, 'rb'))} for r in (49, 50)}
C = pickle.load(open('carts.pkl', 'rb'))
per = collections.defaultdict(collections.Counter)
for r in R:
    if r['rs'] != 'RS2' or r['v'] != 'v0': continue
    for l, d in r['lines'].items():
        if not d['ro'] or d['ro'] == STATE: continue
        e = eps[r['race']][r['eid']]; c = C[r['eid']]; calls = rp.ep_calls(e['body'])
        items = [(s.lower(), s, 1, mu) for s, mu in r['items']]
        ep, _ = rp.make('v0', calls, c['lastidx'], items); m, _ = rp.load('v0')
        cl, info = clause(ep, m, l, r['owner'][l], d['ro'], False)
        sec = r['items'][r['owner'][l] - 1][0].lower()
        src = 'revealed' if d['ro'] in NE[r['race']][r['task']]['RS1'].get(sec, []) else 'inferred'
        per[(r['race'], r['task'], l)][(src, cl.split(':')[0])] += 1
tot = collections.Counter(max(v, key=v.get) for v in per.values())
print('unique listings', len(per)); print(tot)
