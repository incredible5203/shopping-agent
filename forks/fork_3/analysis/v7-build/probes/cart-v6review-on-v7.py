"""C0/C1 terminal store probes against frozen v5 and v6.
Run from private/oro with python3 -I -B. Each row starts at the end of
the repository's scripted basket with an independent, accepting checkout.
A refusal or cap during a write changes what that store holds.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_3')
fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'


def load(version):
    agent = fork / (f'agent_v{version}.py' if version != 7 else 'agent.py')
    assert version == 7 or sha256(agent.read_bytes()).hexdigest() == json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256']
    sys.argv = [str(fixture), str(agent)]
    return runpy.run_path(str(fixture), run_name='cart_fixture')


def probe(f, case):
    s = f['basket']()
    target = {'B100': 1, 'C200': 1}
    held = target.copy()
    cap = None
    if case in ('unrelated', 'duplicate'):
        category = 'spoon' if case == 'unrelated' else 'cup'
        s.rows['X300'] = dict(sku='X300', category=category, price=9, stock=True, properties={'color': 'blue'})
        s.seen_order.append('X300')
        held['X300'] = 1
    if case == 'wrong color':
        s.rows['C200']['properties']['color'] = 'green'
    if case.startswith('cap '):
        cap = int(case.split()[1])
    if case == 'two units over':
        cap = 25
    if case.startswith('two '):
        target['C200'] = 2
        s.items[1].qty = 2
        s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    if cap is not None:
        s.budget = cap
        s.brief['budget_scope'] = 'total'
        s.request += f' Spend at most {cap} in total.'
    if case.startswith('fill '):
        held.pop('C200')
    s.cart_lines = held.copy()
    s.full = s.rows.copy()
    actual, orders, edits = held.copy(), [], []

    def write(args):
        i, n = args['sku'], args['qty']
        edits.append([i, n])
        if case in ('fill exact', 'two units over', 'two units exact'):
            actual[i] = n
            return {'lines': [{'sku': k, 'qty': q, 'price': s.rows[k]['price']} for k, q in actual.items()]}, False
        if case == 'fill false echo':
            return {'success': False, 'sku': i}, False
        if case == 'fill false row':
            return {'success': False, 'sku': i, 'qty': n}, False
        if case == 'fill row error':
            return {'lines': [{'sku': i, 'qty': n, 'error': 'out of stock'}]}, False
        if case == 'fill metadata':
            return {'sku': i, 'requested': n, 'available': 0}, False
        if case == 'fill flag':
            return {'applied': False, 'in_stock': True}, False
        if case == 'fill vague':
            return {}, False
        return {'error': 'refused'}, False

    def buy(args):
        orders.append(actual.copy())
        return {'accepted': True}, True

    router = f['Router'](store={'set_qty': write, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    s.finish(again=False)
    paid = sum(s.rows[i]['price'] * q for i, q in orders[0].items()) if orders else 0
    if case == 'wrong color':
        assert not s.states_needs('C200', 2)
    if case in ('complete', 'fill exact', 'cap 21', 'cap 22'):
        assert orders == [target]
    if case == 'fill refused':
        assert not orders
    return dict(case=case, actions=router.actions, edits=edits, target=target, local=s.cart_lines, bought=orders,
                paid=paid, cap=cap, receipts=getattr(s, 'receipts', {}), blocks=getattr(s, 'c0_blocks', 0),
                c0_after=s.buy_faults() if hasattr(s, 'buy_faults') else None, line_faults_after=s.line_faults())


for version in (6, 7):
    f = load(version)
    for case in ('complete', 'unrelated', 'duplicate', 'wrong color', 'cap 20', 'cap 21', 'cap 22',
                 'two units refused', 'two units exact', 'two units over', 'fill exact', 'fill false echo', 'fill false row',
                 'fill row error', 'fill metadata', 'fill flag', 'fill vague', 'fill refused'):
        print(version, json.dumps(probe(f, case)))
