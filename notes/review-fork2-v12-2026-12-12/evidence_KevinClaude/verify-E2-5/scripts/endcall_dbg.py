import sys, os, json, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto')
import engine51 as E
BASE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/'
eps = pickle.load(open(BASE + 'eps.pkl', 'rb'))
e = next(x for x in eps if x['agent'] == 'train' and x['task'] == 't-a5f4ca068d' and x['val'].startswith('5CAQ'))
calls = E.calls_of(e['body']); j = next(k for k, c in enumerate(calls) if c['step'] == 48)
cart = E.cart_at(calls, j); V = E.Version('v8'); keys, ep0 = E.keys_for(V, calls, j)
secs = {l: (E.section_of(ep0, l) or '') for l in cart}; order = list(dict.fromkeys(secs.values()))
items = [(s.lower(), s, 1, []) for s in order]
ep, store = E.build(V, calls, j, items, keys=keys); store.cart = dict(cart)
E.set_cart(ep, cart, calls[j]['step'] - 1); ep.max_steps = 49
name = ep.roles['refuse']; args = {'reason': 'x'}
print('roles', ep.roles)
print('is_refuse', ep.is_refuse(name, args), 'is_buy', ep.is_buy(ep.roles['buy'], {}))
print('left', ep.left(), 'step', ep.step, 'finished', ep.finished, 'items', [(i.name, i.qty) for i in ep.items])
print('built', ep.built, 'leads', bool(ep.leads), 'pushed', ep.pushed, 'late_held', ep.late_held, 'sound_tried', getattr(ep, 'sound_tried', None))
print('cart_ids', ep.cart_ids(), 'cart_calls', E.safe(ep.cart_calls, {'p-03cb314e4549': 1}, []))
print('order_proven ->', E.safe(ep.order_proven, 'dbg'), 'trace', ep.trace[-5:], 'store calls', store.calls)
