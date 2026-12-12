import sys, os, pickle, collections, json, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from carts import final_cart
race = int(sys.argv[1]); ver = sys.argv[2] if len(sys.argv) > 2 else 'v12'
B = Builder(ver)
eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'rb'))
NP = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/needs51.pkl' if race == 51 else f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay/needs{race}.pkl'
N = pickle.load(open(NP, 'rb'))
out = []
t0 = time.time()
keys = collections.Counter()
for e in eps:
    b = e['body']
    if not (b['passed'] and b['termination_code'] == 'placed_order'):
        continue
    t = e['task']
    rs1 = N.get(t, {}).get('RS1') or {}
    if isinstance(rs1, str): rs1 = eval(rs1)
    calls = [c for s in b['interaction'] for c in (s.get('calls') or [])]
    cart, k = final_cart(calls, race)
    ep0 = B.build(race, calls, k, [])
    ck = ep0.category_key()
    keys[(ck, ep0.price_key, ep0.stock_key)] += 1
    labels = {}
    for i, q in cart.items():
        labels.setdefault(str((ep0.rows.get(i) or {}).get(ck) or ''), q)
    items = [(lab, q, rs1.get(lab.lower(), [])) for lab, q in labels.items()]
    unmatched = [s for s in rs1 if s not in {l.lower() for l in labels}]
    ep = B.build(race, calls, k, items)
    res = {}
    for line in cart:
        held, reasons, owners, settled = gate(ep, line)
        res[line] = [held, reasons, owners]
    out.append(dict(task=t, agent=e['agent'], run=e['run'], eid=e['eid'], cart=cart, res=res, unmatched=unmatched, k=k, steps=b['step_count'], items=items))
pickle.dump(out, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/all{race}_{ver}.pkl', 'wb'))
held = [(r['task'], l, tuple(v[1])) for r in out for l, v in r['res'].items() if v[0] is True]
skip = [(r['task'], l) for r in out for l, v in r['res'].items() if v[0] == 'skip']
print(race, ver, 'episodes', len(out), 'held line-episodes', len(held), 'episodes with a hold', sum(1 for r in out if any(v[0] is True for v in r['res'].values())), 'skipped lines', len(skip), 'unmatched-section eps', sum(1 for r in out if r['unmatched']), 'secs', round(time.time() - t0))
print('keys', keys.most_common(6))
u = collections.Counter((t, l) for t, l, _ in held)
for (t, l), n in sorted(u.items()):
    print('   ', t, l, n, dict(collections.Counter(rs for tt, ll, rs in held if (tt, ll) == (t, l))))
print('unique accepted held', len(u))
