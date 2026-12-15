"""Replay a budget decrease with fork_2's unmodified v21 Store through the
fork_3 fixture router. The model correctly extracts the new limit. The store
accepts a second order. Run from private/oro. Only the two local forks' own
test harnesses and the local frozen v5 and v6 candidates are used.

'lines' passes all store responses through as returned. 'flag' simplifies
only successful writes to an acknowledgement. 'fresh' adds a seeded view
and recent offer timestamps before the first checkout as a positive control.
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



storelib = runpy.run_path('forks/fork_2/analysis/v21-instruments/fixture_store.py', run_name='library')


def lowered(f, amount, evidence, left, units):
    s = f['basket']()
    m = f['m']
    s.cart_lines = {}
    s.brief['budget_scope'] = 'total'
    s.budget = 40
    s.msg_limit = 0
    s.max_steps = s.step + 15
    if units == 2:
        s.items[1].qty = 2
        s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    s.request += ' Spend at most 40 in total.'
    rows = [dict(item_id=i, price=r['price'], in_stock=True) for i, r in s.rows.items()]
    store = storelib['Store'](rows, events=[('budget', amount)], refusal_shape='race', budget_holds=False)
    store.cart = s.cart_lines.copy()
    store.armed = True

    def adapt(name):
        def call(args):
            if name == 'cart_set':
                args = dict(item_id=args['sku'], quantity=args['qty'])
            result = store.respond(dict(action=dict(name=name, args=args)))
            if name == 'cart_set' and evidence == 'flag':
                return {'applied': True}, False
            return result['observation'], result['finished']
        return call

    def model(body):
        if 'THE NOTE:' in json.dumps(body):
            return json.dumps(dict(kind='change', budget=amount))
        return '{}'

    tools = {'set_qty': adapt('cart_set'), 'order': adapt('checkout'), 'decline': adapt('end_without_buying')}
    router = f['Router'](models=model, store=tools)
    f['proxy'].ProxyClient.post_verbose = router
    for sku in ('B100', 'C200'):
        args = dict(sku=sku, qty=units if sku == 'C200' else 1)
        s.run_calls([dict(id=sku, function=dict(name='set_qty', arguments=json.dumps(args)))])
    assert store.cart == s.cart_lines == {'B100': 1, 'C200': units}
    if evidence == 'fresh':
        s.cart_view = store.cart_state()
        s.cart_seen_at = s.step
        s.offer_seen = dict.fromkeys(s.cart_lines, s.step + 1)
        s.step += 1
    s.max_steps = s.step + left
    # Mirror Cairn.run from the first wrap-up, after normal model work ends.
    turn = s.finish(again=True)
    assert 'refused' in turn and s.budget == amount and not s.finished
    if s.left() > 1:
        s.chat = [dict(role='system', content='guide'), dict(role='user', content=turn)]
        s.work(s.loop_calls + 10, m.SPEND_CEILING)
    if not s.finished:
        s.finish()
    assert router.actions == ['set_qty', 'set_qty'] + ['order' if call.startswith('checkout') else 'decline' for call in store.calls[2:]]
    return dict(limit=s.budget, before=40, units=units, evidence=evidence, left_at_start=left,
                calls=store.calls, ended=store.ended, model_calls=router.model_calls,
                blocks=getattr(s, 'c0_blocks', 0), budget_guard=getattr(s, 'v16_guarded', 0))


for v in (6, 7):
    f = load(v)
    for left in [2, 10]:
        for evidence in ['flag', 'lines', 'fresh']:
            for units in [1, 2]:
                for limit in [9 + 11 * units, 10 + 11 * units]:
                    print(v, json.dumps(lowered(f, limit, evidence, left, units)))
