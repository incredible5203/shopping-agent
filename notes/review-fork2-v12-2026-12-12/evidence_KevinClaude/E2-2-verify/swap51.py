import sys, os, pickle, collections, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from carts import final_cart
race = int(sys.argv[1]) if len(sys.argv) > 1 else 51
B = Builder('v12'); m = B.m
eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'rb'))
byeid = {e['eid']: e for e in eps}
out = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/all{race}_v12.pkl', 'rb'))
# field classes from my own cart reconstruction: accepted = in a passed placed order; failed-only = only in failed placed orders
acc = collections.defaultdict(set); failed = collections.defaultdict(set)
for e in eps:
    b = e['body']
    if b['termination_code'] != 'placed_order':
        continue
    calls = [c for s in b['interaction'] for c in (s.get('calls') or [])]
    cart, k = final_cart(calls, race)
    for i in (cart or {}):
        (acc if b['passed'] else failed)[e['task']].add(i)
def cls(t, i):
    return 'accepted' if i in acc[t] else 'failed-only' if i in failed[t] else 'never ordered'
res = collections.Counter(); rows = []
for r in out:
    held = [(l, v) for l, v in r['res'].items() if v[0] is True]
    if not held:
        continue
    e = byeid[r['eid']]
    calls = [c for s in e['body']['interaction'] for c in (s.get('calls') or [])]
    ep = B.build(race, calls, r['k'], r['items'])
    picks = []
    for line, (h, reasons, owners) in held:
        n = owners[0]
        others = {i: q for i, q in r['cart'].items() if i != line}
        pick = next((i for i in ep.ranked_fits(n, set(others) | {line}) if ep.states_needs(i, n)), None)
        picks.append(f'SWAP->{cls(r["task"], pick)}' if pick else 'no proven pick')
        rows.append((r['task'], r['agent'], r['run'], line, pick, cls(r['task'], pick) if pick else None))
    res['/'.join(picks)] += 1
print(race, 'first swap pick of the held line (hold=True path, states_needs, budget ignored):', dict(res))
for x in rows:
    print('  ', x)
