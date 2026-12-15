"""Offline v19/v20 comparison of the end-of-episode cart repair, using checks/finish.py.

From private/oro/forks/fork_2 run
    python3 -I -B finish-Codex.py

Only the two frozen files are loaded. The proxy fixture has no working model or network client.
"""
import json
import runpy
from pathlib import Path

FORK = Path.cwd()
FIX = runpy.run_path(str(FORK / 'checks' / 'finish.py'), run_name='fixture')
BLUE, CHEAP, HOOD = 'p-c00001', 'p-c00009', 'p-h00002'
LISTINGS = FIX['CARDS'] + [
    FIX['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
    FIX['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}),
]


def run(version, *, qty=1, held=1, cap=2000, scope='total', limit=None,
        hood=False, block=None, left=35, alternative=True, direct=False):
    m, client = FIX['load'](str(FORK / f'agent_v{version}.py'))
    items = FIX['TWO'] if hood else [('cardigan', 'Cardigans', qty, ['color: blue'])]
    cart = [(BLUE, held)] + ([(HOOD, 1)] if hood else [])
    ep, store = FIX['episode'](m, client, listings=LISTINGS if alternative else FIX['CARDS'],
                               items=items, budget=cap, scope=scope, cart=cart, steps=len(cart) + left)
    # A store limit is a hard checkout ceiling. Otherwise the fixture accepts a purchase.
    store.limit, store.refusals = limit, left if limit is not None else 0
    calls = []

    def proxy(body):
        action = body['action']
        name, args = action['name'], action.get('args', {})
        if name == 'cart_set':
            code, units = args['item_id'], args['quantity']
            calls.append(f'{code}={units}')
            if code == block and units > 0:
                calls[-1] += ' refused'
                store.step += 1
                return {'observation': {'error': 'quantity unavailable'}, 'finished': False, 'step': store.step}
        elif name == 'checkout':
            calls.append(f"checkout {store.cart_state()['total']}")
        else:
            calls.append(name)
        return store.respond(body)

    client.handler = proxy
    ep.request = (f'Buy {qty} blue cardigan(s)' + (' and one black hoodie' if hood else '')
                  + f' for at most {cap} ' + ('in total.' if scope == 'total' else 'each.'))
    ep.no_credit = False
    ep.in_rate[m.LIGHT] = 1e-3
    ep.cost = ep.limits.spend_hard - 0.006
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    assert ep.starved and ep.left() == left and not calls
    if direct:
        ep.order_proven('finish')
    else:
        ep.end_episode()
    outcome, bought = store.ended or ('unfinished', {})
    return {'outcome': outcome, 'bought': {i: q for i, q in bought.items() if q > 0},
            'calls': calls, 'events': [e['kind'] for e in ep.trace if e['kind'] in (
                'end_counts_fixed', 'cart_refused', 'end_faults', 'proven_order_refused',
                'proven_order', 'forced_buy', 'cart_rebuilt', 'rebuilt_buy', 'forced_refuse')]}


CASES = [
    ('joint repair control', dict(hood=True, limit=2000)),
    ('replacement accepted, 3 steps', dict(hood=True, limit=2000, left=3)),
    ('replacement refused, 3 steps', dict(hood=True, limit=2000, block=CHEAP, left=3)),
    ('2 units at 1200 each', dict(qty=2, held=2, cap=1200, scope='each', limit=2400)),
    ('2 units at 2400 total', dict(qty=2, held=2, cap=2400, limit=2400)),
    ('store limit below local cap', dict(limit=1200)),
    ('quantity edit refused', dict(qty=2, cap=3500, block=BLUE)),
    ('quantity repair, 2 steps', dict(qty=2, cap=3500, left=2)),
    ('quantity repair, 3 steps', dict(qty=2, cap=3500, left=3)),
    ('quantity repair, 4 steps', dict(qty=2, cap=3500, left=4)),
    ('direct order_proven control, 2 steps', dict(qty=2, cap=3500, left=2, direct=True)),
    ('quantity increase above total cap, no alternative', dict(qty=2, alternative=False)),
]
for name, inputs in CASES:
    print(json.dumps({'case': name, 'v19': run(19, **inputs), 'v20': run(20, **inputs)}))
