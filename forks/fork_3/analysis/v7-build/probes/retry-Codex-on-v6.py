"""Exercise ambiguous and partial cart results through real finish and rescue paths.

Run from private/oro. Only the fixture's store, item inputs and model replies are scripted.
Each successful additive call actually adds the requested units to a separate store.
"""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_3')


def load(version):
    agent = fork / (f'agent_v{version}.py' if version != 6 else 'agent.py')
    assert sha256(agent.read_bytes()).hexdigest() == (json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256'] if version != 6 else '3f0fe412e1aab1c202aedae098c9be29f094bea8e876b6aa49c5d6e396db8acd')
    fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'
    sys.argv = [str(fixture), str(agent)]
    return runpy.run_path(str(fixture), run_name='cart_fixture')


def probe(f, mode, view=False):
    ep = f['basket']()
    additive = mode.startswith('add')
    target = {'B100': 1, 'C200': 1 if additive else 2}
    if additive:
        ep.roles['cart'] = 'change_cart'
        ep.schemas['change_cart'] = f['tool']('change_cart', sku={'type': 'string'},
            qty={'type': 'integer', 'minimum': 1},
            operation={'type': 'string', 'enum': ['add', 'remove']})['function']['parameters']
    else:
        ep.items[1].qty = 2
        ep.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    if view:
        ep.roles['cart_view'] = 'view_cart'
        ep.schemas['view_cart'] = f['tool']('view_cart')['function']['parameters']
    actual = ep.cart_lines.copy()
    writes, purchases = [], []

    def store_write(args):
        route = next(frame.function for frame in inspect.stack() if frame.function in ('fill_short_cart', 'place_lines'))
        i, units = args['sku'], args['qty']
        if additive:
            assert args['operation'] == 'add'
            actual[i] = actual.get(i, 0) + units
        else:
            actual[i] = units if mode == 'set complete' else min(units, 1)
        receipt = {'id': i, 'qty': actual[i]}
        if mode == 'add vague' or (mode == 'add vague then count' and not writes):
            receipt = {'status': 'Cart updated.'}
        if mode == 'add empty then count' and not writes:
            receipt = {}
        if mode == 'set capped then flag' and writes:
            receipt = {'went_through': True}
        writes.append(dict(route=route, request=args, response=receipt))
        return receipt, False

    def buy(args):
        purchases.append(actual.copy())
        return {'accepted': True}, True

    def read(args):
        return {'lines': [{'sku': i, 'qty': q} for i, q in actual.items()]}, False

    router = f['Router'](store={ep.roles['cart']: store_write, 'order': buy,
                                'view_cart': read, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    ep.finish(again=True)
    bought = purchases[0] if purchases else None
    outcome = ('correct' if bought == target else 'wrong order') if bought else (
        'missed complete cart' if actual == target else 'no purchase')
    return dict(actions=router.actions, writes=writes, local=ep.cart_lines, store=actual,
                requested=target, purchased=bought, outcome=outcome)


fixtures = {f'v{v}': load(v) for v in (4, 5, 6)}
for mode, view in [('add count', False), ('add vague', False), ('add vague then count', False),
                   ('add empty then count', False), ('add vague then count', True),
                   ('set complete', False), ('set capped', False), ('set capped then flag', False),
                   ('set capped then flag', True)]:
    result = {v: probe(f, mode, view) for v, f in fixtures.items()}
    if mode == 'set capped then flag' and not view:
        public = fork / 'analysis/v5-build/out/probes/cart.jsonl'
        row = next(r for r in map(json.loads, public.read_text().splitlines()) if r['case'] == 'acknowledged one of two')
        for here, there in [('actions', 'actions'), ('local', 'recorded'), ('store', 'store'), ('purchased', 'bought')]:
            assert result['v5'][here] == row['v5'][there]
    print(json.dumps(dict(case=mode, view=view, **result)))
