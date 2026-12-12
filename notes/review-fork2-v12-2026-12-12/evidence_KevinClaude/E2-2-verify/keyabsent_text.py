"""For KEY-ABSENT holds (12093/12083) under RS1: is the wanted value stated elsewhere in the held listing's record
(another fact key's value, or the title/description text)? Split by passed/failed order and the first swap pick class."""
import sys, os, pickle, collections, json, re
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from carts import final_cart
from clause import clause_of
race = int(sys.argv[1])
B = Builder('v12'); m = B.m
eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'rb'))
NP = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/needs51.pkl' if race == 51 else f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay/needs{race}.pkl'
N = pickle.load(open(NP, 'rb'))
acc = collections.defaultdict(set); failed = collections.defaultdict(set); carts = {}
for e in eps:
    b = e['body']
    if b['termination_code'] != 'placed_order':
        continue
    calls = [c for s in b['interaction'] for c in (s.get('calls') or [])]
    cart, k = final_cart(calls, race)
    carts[e['eid']] = (calls, cart, k)
    for i in (cart or {}):
        (acc if b['passed'] else failed)[e['task']].add(i)
def cls(t, i):
    return 'accepted' if i in acc[t] else 'failed-only' if i in failed[t] else 'never ordered'
stats = collections.Counter(); uniq = collections.defaultdict(set)
for e in eps:
    b = e['body']
    if b['termination_code'] != 'placed_order' or e['eid'] not in carts:
        continue
    calls, cart, k = carts[e['eid']]
    t = e['task']
    rs1 = N.get(t, {}).get('RS1') or {}
    if isinstance(rs1, str): rs1 = eval(rs1)
    if not rs1 or not cart:
        continue
    ep0 = B.build(race, calls, k, [])
    ck = ep0.category_key()
    labels = {}
    for i, q in cart.items():
        labels.setdefault(str((ep0.rows.get(i) or {}).get(ck) or ''), q)
    items = [(lab, q, rs1.get(lab.lower(), [])) for lab, q in labels.items()]
    ep = B.build(race, calls, k, items)
    for line in cart:
        held, reasons, owners, settled = gate(ep, line)
        if held is not True:
            continue
        n = owners[0]
        c, need = clause_of(ep, m, line, n)
        if 'KEY-ABSENT' not in c:
            continue
        prop, _, value = need.partition(':'); value = m._bare_value(value).strip()
        if re.match(m.NEAR_NEGATED, value, re.I):
            value = re.sub(m.NEAR_NEGATED, '', value, count=1, flags=re.I).strip()
        rec = ep.full[line]; block = m._fact_block(rec) or {}
        texts = [str(v) for k2, v in rec.items() if isinstance(v, str) and k2 not in block]
        elsewhere = any(m._near_holds(value, str(v)) for v in block.values()) or any(m._near_holds(value, x) for x in texts)
        others = {i: q for i, q in cart.items() if i != line}
        pick = next((i for i in ep.ranked_fits(n, set(others) | {line}) if ep.states_needs(i, n)), None)
        side = 'PASSED' if b['passed'] else 'FAILED'
        key = (side, 'held ' + cls(t, line), ('swap->' + cls(t, pick)) if pick else 'no pick', 'value stated elsewhere' if elsewhere else 'value NOT in record')
        stats[key] += 1
        uniq[key].add((t, line, need))
for k2, v in sorted(stats.items()):
    print(race, k2, v, 'unique', len(uniq[k2]))
