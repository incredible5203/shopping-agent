"""Send a quantity edit through the model tool path, then use the real ending.
The store applies every write without returning an explicit receipt. A read
may succeed, fail, or return an uninformative status. Run in private/oro.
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



def pending_probe(f, mode):
    s = f['basket']()
    target = {'B100': 1, 'C200': 1}
    s.cart_lines = target.copy()
    actual, orders = target.copy(), []
    if mode != 'absent':
        s.roles['cart_view'] = 'view_cart'
        s.tools.append(f['tool']('view_cart'))
        s.schemas['view_cart'] = s.tools[-1]['function']['parameters']

    def write(args):
        actual[args['sku']] = args['qty']
        return {}, False

    def buy(args):
        orders.append(actual.copy())
        return {'accepted': True}, True

    def view(args):
        if mode == 'error':
            return {'error': 'cannot read cart'}, False
        if mode == 'vague':
            return {'status': 'not available yet'}, False
        return {'lines': [{'sku': k, 'qty': q} for k, q in actual.items()]}, False

    router = f['Router'](store={'set_qty': write, 'view_cart': view, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    s.run_calls([dict(id='1', function=dict(name='set_qty', arguments=json.dumps(dict(sku='C200', qty=2))))])
    pre = dict(actions=list(router.actions), local=s.cart_lines.copy(), pending=getattr(s, 'cart_pending', {}).copy(),
               store=actual.copy())
    s.finish(again=False)
    assert pre["store"] == {"B100": 1, "C200": 2}
    return dict(view=mode, before_finish=pre, actions=router.actions, receipts=getattr(s, 'receipts', {}),
                local=s.cart_lines, bought=orders, target=target, blocks=getattr(s, 'c0_blocks', 0),
                pending=getattr(s, 'cart_pending', {}))


for v in (6, 7):
    f = load(v)
    for mode in ('absent', 'exact', 'error', 'vague'):
        print(v, json.dumps(pending_probe(f, mode)))
