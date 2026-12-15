"""Approval in agent_main with only a local proxy and a clock without sleeps.

Run from private/oro with the v3 file extracted from 9b48e488a as argument.
The first loop adds an item, then idles until the built-in fallback. After a
refusal the model either idles or always explicitly calls the decline tool.
The model never requests checkout. Stack inspection identifies the caller.
"""
import inspect
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
FIXTURE = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
V3 = Path(sys.argv[1])
SKU = 'p-c10000000001'


def run(f, approved, steps, retry):
    tool, m, proxy = f['tool'], f['m'], f['proxy']
    tools = [tool('set_quantity', sku=dict(type='string'), qty=dict(type='integer', minimum=0)),
             tool('order'), tool('ask', words=dict(type='string')), tool('decline')]
    listing = dict(sku=SKU, title='Red bowl', category='bowl', price=10, stock=True,
                   properties=dict(color='red', size='large'))
    query = ('Buy the red bowl. Ask for my approval before ordering. '
             'Do not order if I refuse. You have one message.')
    brief = dict(items=[dict(name='bowl', shelf='bowl', quantity=1, musts=['color: red'])],
                 roles=dict(cart='set_quantity', buy='order', refuse='decline', ask='ask'),
                 messages=1, steps=steps,
                 process=[dict(when='order', step='Ask for approval before ordering', messages=1)])
    view = dict(query=query, tools=tools, max_steps=steps, opening={'results': [listing]})
    answer = 'Yes, proceed.' if approved else 'No, do not place the order.'
    store_actions, requested, gates, routes = [], [], [], []

    def router(path, body):
        if path.startswith('/environment'):
            name = body['action']['name']
            store_actions.append(name)
            if name in ('decline', 'order'):
                routes.extend(x.function for x in inspect.stack() if x.function != 'router')
                del routes[routes.index('agent_main') + 1:]
            obs = {'set_quantity': dict(lines=[dict(sku=SKU, qty=1)]), 'ask': dict(reply=answer)}
            return proxy.Result(dict(step=body['step'], observation=obs.get(name, {}),
                                     finished=name in ('order', 'decline')))
        kind = m._spend_kind(body['messages'])
        reply = {}
        if kind == 'brief':
            reply = brief
        if kind == 'loop' and (not requested or (gates and retry == 'decline')):
            name = 'set_quantity' if not requested else 'decline'
            args = dict(sku=SKU, qty=1) if not requested else {}
            requested.append(name)
            call = dict(id=f'call-{len(requested)}', type='function',
                        function=dict(name=name, arguments=json.dumps(args)))
            return proxy.Result(dict(choices=[dict(message=dict(tool_calls=[call]))], usage=dict(cost=.0005)))
        if kind == 'gate':
            if not gates:
                gates.append('ask')
                reply = dict(steps=[dict(done=False, lines=[])],
                             call=dict(tool='ask', args=dict(words='May I order this basket?')))
            else:
                gates.append('yes' if approved else 'hold')
                reply = dict(steps=[dict(done=approved, lines=[1])], call=None,
                             hold='' if approved else 'Shopper refused. Do not buy.')
        return f['g3'].reply(proxy, json.dumps(reply), .0005)

    proxy.ProxyClient.post_verbose = staticmethod(router)
    dialogue = m.agent_main({'environment': {'binding': {}, 'policy_view': view}})
    assert [turn['tool_call']['name'] for turn in dialogue] == store_actions
    assert dialogue[-1]['environment_result']['finished']
    return dict(model_tools=requested, gate=gates, shopper=answer, store=store_actions, route=routes)


for arm, path in [('v3', V3), ('v4', FORK / 'agent_v4.py')]:
    sys.argv = [str(FIXTURE), str(path)]
    fixture = runpy.run_path(str(FIXTURE), run_name='fixture')
    for approved, steps, retry in [(True, 3, 'idle'), (False, 3, 'idle'),
                                   (False, 10, 'idle'), (False, 10, 'decline')]:
        print(json.dumps(dict(arm=arm, steps=steps, retry=retry, **run(fixture, approved, steps, retry))))
