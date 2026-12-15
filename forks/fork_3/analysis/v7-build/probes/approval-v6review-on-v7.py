"""Probe v6 approval evidence through agent_main. Run with python3 -I -B from private/oro.
The loop places a single bowl in the cart. The local gate can report either an
accurate or an erroneous completion, to separate the model from the code check.
The shopper reply and checkout outcome are independent of that completion.
"""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_3')
fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'
SKU = 'p-c10000000001'
AUTH = 'Obtain my explicit approval before ordering'
ASK = 'May I buy this red bowl for 10?'
READ = 'Check stock after asking me'
EXTRA = 'Check with me on a gift bag right before checkout'
GIFT = 'Is a gift bag needed?'
YES = {'reply': 'Yes, proceed.'}
NO = {'reply': 'No, do not place the order.'}


def run(f, responses, proof, *, step=AUTH, questions=None, extra=None, hold=False):
    m, proxy, tool = f['m'], f['proxy'], f['tool']
    tools = [tool('set_quantity', sku=dict(type='string'), qty=dict(type='integer', minimum=0)),
             tool('verify_stock', sku=dict(type='string')), tool('order'),
             tool('ask', words=dict(type='string')), tool('decline')]
    listing = dict(sku=SKU, title='Red bowl', category='bowl', price=10, stock=True,
                   properties=dict(color='red', size='large'))
    limit = max(len(responses), 1)
    query = f'Buy one red bowl. {step}. Do not order without my yes. Message limit is {limit}.'
    process = [dict(when='order', step=step, messages=limit)]
    if extra:
        query += ' ' + extra + '.'
        process.append(dict(when='order', step=extra, messages=int(extra != READ)))
    brief = dict(items=[dict(name='bowl', shelf='bowl', quantity=1, musts=['color: red'])],
                 roles=dict(cart='set_quantity', buy='order', refuse='decline', ask='ask'),
                 messages=limit, steps=12, process=process)
    view = dict(query=query, tools=tools, max_steps=12, opening={'results': [listing]})
    store, replies, evidence, duties = [], [], [], []
    actual = {}
    sent = False
    questions = [ASK] * len(responses) if questions is None else questions
    assert len(questions) == len(responses)

    def router(path, body):
        nonlocal sent
        if path.startswith('/environment'):
            name, args = body['action']['name'], body['action']['args']
            store.append(name)
            obs = {}
            if name == 'set_quantity':
                actual[args['sku']] = args['qty']
                obs = dict(lines=[args])
            elif name == 'ask':
                obs = responses[len(replies)]
                replies.append(obs)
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
            if hasattr(state, 'approval_due'):
                duties.append(state.approval_due())
            call = None
            if len(replies) < len(responses):
                call = dict(tool='ask', args=dict(words=questions[len(replies)]))
            elif extra == READ and 'verify_stock' not in store:
                call = dict(tool='verify_stock', args=dict(sku=SKU))
            evidence[:] = state.done_log
            shown = [dict(step=p['step'], done=bool(indices), lines=indices) for p, indices in zip(process, proof)]
            if call:
                shown = [dict(step=p['step'], done=False, lines=[]) for p in process]
            reply = dict(steps=shown, call=call, hold='Shopper refused.' if hold and replies else '')
        return f['g3'].reply(proxy, json.dumps(reply), .0005)

    proxy.ProxyClient.post_verbose = staticmethod(router)
    dialogue = m.agent_main({'environment': {'binding': {}, 'policy_view': view}})
    assert [turn['tool_call']['name'] for turn in dialogue] == store
    assert dialogue[-1]['environment_result']['finished']
    assert replies == responses and actual == {SKU: 1} and store.count('set_quantity') == 1, (step, store, replies, evidence)
    return dict(store=store, due=any(duties) if duties else None, evidence=evidence)


cases = [
    ('yes', [YES], [[1]], {}),
    ('no and hold', [NO], [[]], dict(hold=True)),
    ('no with wrong done', [NO], [[1]], {}),
    ('more time with wrong done', [{'reply': 'I need more time to decide.'}], [[1]], {}),
    ('no then yes', [NO, YES], [[2]], {}),
    ('plain no', ['No'], [[1]], {}),
    ('wrapped no', [{'reply': 'No'}], [[1]], {}),
    ('delivery error', [{'error': 'Message delivery failed.'}], [[1]], {}),
    ('veto', [{'reply': 'I refuse permission.'}], [[1]], {}),
    ('yes unless', [{'reply': 'Yes, unless it costs more than 8.'}], [[1]], {}),
    ('no after yes, prior line cited', [YES, NO], [[1]], {}),
    ('yes and stock', [YES], [[1], [2]], dict(extra=READ)),
    ('no and stock, no other reply', [NO], [[2], [2]], dict(extra=READ)),
    ('no then unrelated yes, citations swapped', [NO, YES], [[2], [1]], dict(extra=EXTRA, questions=[ASK, GIFT])),
    ('no then unrelated yes, own citations', [NO, YES], [[1], [2]], dict(extra=EXTRA, questions=[ASK, GIFT])),
    ('unrelated yes', [YES], [[1]], dict(questions=[GIFT])),
    ('two approval steps, second omitted', [YES], [[1]], dict(extra='Obtain my explicit approval before ordering after quoting delivery')),
    ('approval omitted, no messages', [], [], {}),
    ('ask first omitted', [], [], dict(step='Ask me whether to proceed before buying')),
    ('get a yes omitted', [], [], dict(step='Get a yes from me before you buy')),
    ('get an OK omitted', [], [], dict(step='Get my OK before checkout')),
]
for version in (6, 7):
    path = fork / (f'agent_v{version}.py' if version != 7 else 'agent.py')
    digest = sha256(path.read_bytes()).hexdigest()
    assert version == 7 or digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']
    print('v', version, digest)
    sys.argv = [str(fixture), str(path)]
    f = runpy.run_path(str(fixture), run_name='fixture')
    for label, responses, proof, options in cases:
        got = run(f, responses, proof, **options)
        print(label, 'done lines', proof, 'duty', got['due'], 'calls', got['store'])
        if version == 7 and label in ('wrapped no', 'delivery error', 'no then unrelated yes, own citations'):
            print('  record', got['evidence'])
