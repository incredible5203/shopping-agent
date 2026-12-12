"""Train v2 (race 51): the cart changes and no-purchase calls where v12's gate (= v8's) holds a cart line under the
requirements train itself had heard (OWN). Does the actual change match the gate's own swap pick (agent code), and how
did the run end?"""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
os.environ['RACE'] = sys.argv[1]; VER = sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
import stepsN as S
S.init(); V = E.Version(VER); S.V = V
eps = {(e['agent'], e['task'], e['run']): e for e in S.eps}
R = [json.loads(l) for l in open(f'steps{sys.argv[1]}.jsonl')]
for r in R:
    if r['agent'] != 'train' or not r.get('gate'): continue
    g = r['gate']['OWN']; rl = g['ruled_lines_read'] if isinstance(g['ruled_lines_read'], list) else []
    if not rl: continue
    if r['role'] == 'buy' and r['ok']: continue
    e = eps[('train', r['task'], r['run'])]; calls = E.calls_of(e['body']); j = r['j']; cart = r['cart']
    keys, ep0 = E.keys_for(V, calls, j)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}; order = list(dict.fromkeys(secs.values()))
    src = S.own_needs(r['task'], calls, j, order)
    items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(src.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, j, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}; store.cart = dict(cart)
    E.set_cart(ep, cart, 0); ep.max_steps = ep.step + max(g['left'], 4)
    before = {i: q for i, q in store.cart.items() if q}
    txt = E.safe(ep.ruled_hold)
    after = {i: q for i, q in store.cart.items() if q}
    pick = [i for i in after if i not in before]
    actual = [i for i in (r['after'] or {}) if i not in cart] if r['role'] == 'cart' else None
    acc = S.ACC.get(r['task'], set())
    print(f"{r['task']} run{r['run']} {r['val']} {'PASS' if r['passed'] else 'FAIL'} {r['role']}@{r['step']} left={g['left']} held={[(x[0], x[2], 'acc' if x[0] in acc else '-') for x in rl]}")
    print(f"      gate's own swap pick={pick} ({'acc' if pick and pick[0] in acc else '-'}); actual change added={actual}; removed={[l for l in cart if r['after'] is not None and l not in r['after']] if r['role']=='cart' else None}; ruled_hold says: {str(txt)[:160]}")
