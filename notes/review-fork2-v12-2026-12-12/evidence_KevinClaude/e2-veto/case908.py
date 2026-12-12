"""t-908d998fcc: train run0 (Crucible, declined at step 33 with p-0c8017cd7c16 carted) and the other runs of train and sasu_v8.
Replays v12's gates at each ending call under H1 (the request's colour must kept after the store's relaxation note) and
H2 (dropped). The colour wording is inferred from train's own searches ('silver women's boots', 'colour silver').
max_steps=35 is inferred: 27 of 72 runs on this task end at step 35, none later."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E, harness as H
eps = pickle.load(open('eps51.pkl', 'rb'))
acc = pickle.load(open('accepted51.pkl', 'rb'))
V = E.Version('v12')
T = 't-908d998fcc'; SEC = "Women's Boots"
MAX = 35
def late_exec(ep, store, left):
    stuck = ep.ruled_lines(read=True)
    out = {'left': ep.left(), 'stuck': [(s[0], s[2]) for s in stuck]}
    if stuck and 1 <= ep.left() <= max(ep.limits.hold_steps, ep.tail() + 2):
        ok = E.safe(ep.order_proven, 'late ruled decline'); out['order_proven'] = ok
        if ok is not True:
            ep.decline_now(ep.roles.get('refuse'))
        out['env_calls'] = list(store.calls); out['ended'] = store.ended
    return out
for e in eps:
    if e['task'] != T or e['agent'] not in ('train', 'sasu_v8'): continue
    calls = E.calls_of(e['body'])
    for j, c in enumerate(calls):
        if c['role'] not in ('buy', 'refuse'): continue
        cart = E.cart_at(calls, j)
        rec = None
        for hyp, needs in (('H1 colour kept', ['color: silver']), ('H2 colour dropped', [])):
            ep, store = E.build(V, calls, j, [(SEC.lower(), SEC, 1, needs)])
            store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
            store.cart = dict(cart)
            ep.max_steps = MAX
            E.set_cart(ep, cart, c['step'] - 1)
            ep.max_steps = MAX
            lines = {l: {'ruled_out': ep.ruled_out(l, 1, True), 'line_proven': ep.line_proven(l, 1), 'states_needs': ep.states_needs(l, 1),
                         'colour values': ep.own_values(l, 'color')} for l in cart}
            pb = E.safe(ep.proven_basket)
            res = {'cart_sound': E.safe(ep.cart_sound), 'ruled_lines_read': E.safe(ep.ruled_lines, None, True), 'proven_basket': pb,
                   'proven_basket_accepted': (all(p in acc[T] for p in pb) if isinstance(pb, dict) else None)}
            ex = late_exec(ep, store, MAX - (c['step'] - 1)) if cart and c['role'] == 'buy' or cart else None
            print(f"{e['agent']} run{e['run']} {e['val'][:8]} {'PASS' if e['body']['passed'] else 'FAIL'} call {c['role']}@{c['step']} ok={E.ok_finish(c['obs'])} left={MAX-(c['step']-1)} cart={cart} accepted={[l for l in cart if l in acc[T]]} | {hyp}: lines={lines} {res}")
            if ex: print('      late_ruled_decline replay if this were a checkout:', ex)
