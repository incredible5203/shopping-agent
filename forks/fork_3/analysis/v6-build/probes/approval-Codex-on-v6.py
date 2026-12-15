"""Replay authorization through agent_main. Run with python3 -I -B from private/oro.

The fixture provides a local proxy and a clock without sleeps. The loop only
adds one bowl. The gate asks for approval and reports a hold on each explicit
refusal. It reports approval done only on a yes. Record the hold observed in
the agent during the next call without altering the running agent.
"""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
FIXTURE = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
SKU = 'p-c10000000001'
YES, NO = 'Yes, proceed.', 'No, do not place the order.'
PENDING = 'I need more time to decide.'
AUTH = 'Obtain my explicit approval before ordering'
STOCK = 'Check availability after asking for approval'


def run(f, replies, stock):
    tool, m, proxy = f['tool'], f['m'], f['proxy']
    tools = [tool('set_quantity', sku=dict(type='string'), qty=dict(type='integer', minimum=0)),
             tool('verify_stock', sku=dict(type='string')), tool('order'),
             tool('ask', words=dict(type='string')), tool('decline')]
    listing = dict(sku=SKU, title='Red bowl', category='bowl', price=10, stock=True,
                   properties=dict(color='red', size='large'))
    query = f'Buy one red bowl. {AUTH}. Do not order without my yes. Message limit is {len(replies)}.'
    process = [dict(when='order', step=AUTH, messages=len(replies))]
    if stock:
        query += ' ' + STOCK + '.'
        process.append(dict(when='order', step=STOCK, messages=0))
    brief = dict(items=[dict(name='bowl', shelf='bowl', quantity=1, musts=['color: red'])],
                 roles=dict(cart='set_quantity', buy='order', refuse='decline', ask='ask'),
                 messages=len(replies), steps=10, process=process)
    view = dict(query=query, tools=tools, max_steps=10, opening={'results': [listing]})
    store, shopper, gates = [], [], []
    cart = {}
    sent = False

    def router(path, body):
        nonlocal sent
        if path.startswith('/environment'):
            name, args = body['action']['name'], body['action']['args']
            store.append(name)
            obs = {}
            if name == 'set_quantity':
                cart[args['sku']] = args['qty']
                obs = dict(lines=[args])
            elif name == 'ask':
                shopper.append(replies[len(shopper)])
                obs = dict(reply=shopper[-1])
            elif name == 'verify_stock':
                obs = dict(sku=SKU, available=True)
            return proxy.Result(dict(step=body['step'], observation=obs, finished=name in ('order', 'decline')))
        kind = m._spend_kind(body['messages'])
        reply = {}
        if kind == 'brief':
            reply = brief
        elif kind == 'loop' and not sent:
            sent = True
            call = dict(id='cart', type='function', function=dict(name='set_quantity',
                        arguments=json.dumps(dict(sku=SKU, qty=1))))
            return proxy.Result(dict(choices=[dict(message=dict(tool_calls=[call]))], usage=dict(cost=.0005)))
        elif kind == 'gate':
            state = next(s.frame.f_locals['self'] for s in inspect.stack() if s.function == 'gate')
            approved = bool(shopper and shopper[-1] == YES)
            steps = [dict(step=AUTH, done=approved, lines=[len(shopper)] if approved else [])]
            verified = 'verify_stock' in store
            if stock:
                steps.append(dict(step=STOCK, done=verified, lines=[2] if verified else []))
            fresh_no = bool(gates and gates[-1]['call'] == 'ask' and shopper[-1] == NO)
            call = None
            if not fresh_no and not approved and len(shopper) < len(replies):
                call = dict(tool='ask', args=dict(words='May I order this basket?'))
            elif stock and not verified and not fresh_no:
                call = dict(tool='verify_stock', args=dict(sku=SKU))
            reply = dict(steps=steps, call=call, hold='Shopper refused. Do not buy.' if fresh_no else '')
            gates.append(dict(held_on_entry=state.__dict__.get('order_hold'), approval_done=approved,
                              call=call and call['tool'], hold=fresh_no))
        return f['g3'].reply(proxy, json.dumps(reply), .0005)

    proxy.ProxyClient.post_verbose = staticmethod(router)
    dialogue = m.agent_main({'environment': {'binding': {}, 'policy_view': view}})
    assert [turn['tool_call']['name'] for turn in dialogue] == store
    assert dialogue[-1]['environment_result']['finished']
    assert shopper == replies and cart == {SKU: 1} and store.count('set_quantity') == 1
    return dict(shopper=shopper, gate=gates, store=store, cart=cart,
                unauthorized=store[-1] == 'order' and YES not in shopper)


cases = [('yes', [YES], False), ('no', [NO], False), ('no then yes', [NO, YES], False),
         ('no twice', [NO, NO], False), ('no then undecided', [NO, PENDING], False),
         ('yes then stock check', [YES], True), ('no then stock check', [NO], True)]
for version, digest in [('v4', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'),
                        ('v5', 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'), ('v6', 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913')]:
    path = FORK / (f'agent_{version}.py' if version != 'v6' else 'agent.py')
    assert sha256(path.read_bytes()).hexdigest() == digest
    sys.argv = [str(FIXTURE), str(path)]
    fixture = runpy.run_path(str(FIXTURE), run_name='fixture')
    for label, answers, check_stock in cases:
        print(json.dumps(dict(version=version, case=label, **run(fixture, answers, check_stock))))
