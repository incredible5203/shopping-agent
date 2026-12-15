"""Run from private/oro/forks/fork_2 with python3 -I -B distinct-Codex.py.

Both versions receive the same two extracted items. Only the shopper's
request states that the two products must differ. All prices and attributes
are available before the loop ends. Checkout refuses totals over 3,150.
"""
import json
import runpy
from pathlib import Path

FORK = Path.cwd()
FIX = runpy.run_path(str(FORK / 'checks' / 'finish.py'), run_name='fixture')
BLUE, CHEAP, RED = 'p-c00001', 'p-c00009', 'p-c00010'
REQUEST = ('Buy two units of a blue cardigan and one unit of a different cotton cardigan, '
           'for at most 3150 in total.')


def run(version, material):
    m, client = FIX['load'](str(FORK / f'agent_v{version}.py'))
    cards = FIX['CARDS'] + [
        FIX['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': material}),
        FIX['listing'](RED, 'Cardigans', 1100, {'color': 'red', 'material': 'cotton'}),
    ]
    items = [('cardigan', 'Cardigans', 2, ['color: blue']), ('cardigan', 'Cardigans', 1, ['material: cotton'])]
    ep, store = FIX['episode'](m, client, listings=cards, items=items, budget=3150, cart=[(BLUE, 2), (RED, 1)])
    store.refusals = ep.max_steps
    ep.request = REQUEST
    assert ep.merge_twins() == {1: 1, 2: 2}
    ep.no_credit = False
    ep.in_rate[m.LIGHT] = 1e-3
    ep.cost = ep.limits.spend_hard - 0.006
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    assert ep.starved
    ep.end_episode()
    outcome, bought = store.ended or ('unfinished', {})
    return {'outcome': outcome, 'bought': {i: q for i, q in bought.items() if q > 0},
            'total': store.cart_state()['total'], 'calls_after_setup': store.calls[2:],
            'events': [e['kind'] for e in ep.trace if e['kind'] in (
                'end_faults', 'proven_order', 'forced_buy', 'cart_rebuilt', 'rebuilt_buy')]}


for material in ('wool', 'cotton'):
    print(json.dumps({'cheap_blue_material': material, 'v19': run(19, material), 'v20': run(20, material)}))
