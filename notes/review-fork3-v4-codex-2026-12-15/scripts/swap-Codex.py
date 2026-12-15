"""Offline v3/v4 comparisons for A2. Start in private/oro.

Pass a trusted v3 file from 9b48e488a as the first argument. The builder's
fixture supplies a scripted proxy. This probe tracks store quantities separately
from the agent's own cart. It uses no external model or store.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
V3 = Path(sys.argv[1])
V4 = FORK / 'agent_v4.py'
assert sha256(V3.read_bytes()).hexdigest() == '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'
assert sha256(V4.read_bytes()).hexdigest() == 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'


def load(path):
    fixture = str(FORK / 'analysis/v4-build/guard_fixtures_v4.py')
    old = sys.argv
    try:
        sys.argv = [fixture, str(path)]
        return runpy.run_path(fixture, run_name='cart_fixture')
    finally:
        sys.argv = old


def probe(f, case):
    # The fixture and a positive compatibility check are the builder's controls.
    # The agent's actual run_calls, cheaper_set and checkout path are exercised.
    s, m, proxy = f['basket'](), f['m'], f['proxy']
    s.request = 'Buy the cheapest phone and case that work together.'
    s.brief = {'pick': 'cheapest'}
    s.items = [m.Item('phone', 'phone', 1, []), m.Item('case', 'case', 1, [])]
    s.rows = {i: dict(sku=i, category=c, price=p, stock=True, properties={}) for i, c, p in
              (('D1', 'phone', 100), ('D2', 'phone', 60), ('P1', 'case', 10), ('P2', 'case', 9))}
    s.full = s.rows.copy()
    s.cart_lines = {'D1': 1, 'P1': 1}
    s.seen_order = list(s.rows)
    s.bound = [(2, 1)]
    s.pair_fits = lambda *a: True

    def approve(planned=None, others=True):
        s.verdicts[s.check_key(planned or s.cart_ids())] = True
        return ''

    s.check_cart = approve
    cart, ops, purchases = s.cart_lines.copy(), [], []

    def router(self, path, body):
        if not path.startswith('/environment'):
            return f['g3'].reply(proxy, '{}', 0.0005)
        name, args = body['action']['name'], body['action']['args']
        ops.append((name, args))
        if name == 'set_qty':
            if args['sku'] == 'P2' and case == 'http422':
                return proxy.Result(None, {'status': 422, 'body': 'Invalid quantity'})
            if args['sku'] == 'P2' and case == 'refused':
                return proxy.Result({'step': body['step'], 'observation': {'error': 'Invalid quantity'},
                                     'finished': False})
            if args['qty'] == 0:
                cart.pop(args['sku'], None)
            else:
                cart[args['sku']] = args['qty']
        if name == 'order':
            purchases.append(cart.copy())
        obs = {'lines': [dict(sku=i, qty=q) for i, q in cart.items()]}
        return proxy.Result({'step': body['step'], 'observation': obs, 'finished': name in ('order', 'decline')})

    proxy.ProxyClient.post_verbose = router
    text = s.run_calls([{'id': 'case', 'function': {'name': 'order', 'arguments': '{}'}}])
    return dict(actions=ops, recorded=s.cart_lines, store=cart,
                bought=purchases[0] if purchases else None, feedback=text[0][1])


fixtures = {'v3': load(V3), 'v4': load(V4)}
for case in ('accepted', 'refused', 'http422'):
    results = {version: probe(f, case) for version, f in fixtures.items()}
    print(json.dumps(dict(case=case, **results)))
