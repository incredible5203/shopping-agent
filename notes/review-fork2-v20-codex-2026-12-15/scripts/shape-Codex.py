"""Compare the two fault checks on identical cart states. Run from forks/fork_2."""
import json
import runpy

fixture = runpy.run_path('checks/finish.py', run_name='fixture')
BLUE, CHEAP, HOOD = 'p-c00001', 'p-c00009', 'p-h00002'
cards = fixture['CARDS'] + [
    fixture['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
    fixture['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}),
]


def run(version, case, direct):
    module, client = fixture['load'](f'agent_v{version}.py')
    qty = 2 if case == 'bulk' else 1
    items = [('cardigan', 'Cardigans', qty, ['color: blue'])]
    cart = {'duplicate': [(BLUE, 1), (CHEAP, 1)], 'other': [(HOOD, 1)], 'bulk': [(BLUE, 1)]}[case]
    ep, store = fixture['episode'](module, client, listings=cards, items=items, budget=3500, cart=cart)
    if case == 'bulk':
        ep.schemas['cart_set'] = {'type': 'object', 'required': ['lines'], 'properties': {
            'lines': {'type': 'array', 'items': ep.schemas['cart_set']}}}

        def bulk(body):
            action = body['action']
            if action['name'] != 'cart_set':
                return store.respond(body)
            store.step += 1
            store.cart = {line['item_id']: line['quantity'] for line in action['args']['lines']}
            return {'observation': store.cart_state(), 'finished': False, 'step': store.step}

        client.handler = bulk
    ep.request = f'Buy {qty} blue cardigan(s) for at most 3500 in total.'
    ep.no_credit = False
    ep.in_rate[module.LIGHT] = 1e-3
    ep.cost = ep.limits.spend_hard - 0.006
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    assert ep.starved
    if direct == 'checks':
        return dict(line_faults=ep.line_faults(False), end_faults=ep.end_faults())
    if direct:
        ep.order_proven('finish')
    else:
        ep.end_episode()
    state, bought = store.ended
    return state, {i: q for i, q in bought.items() if q > 0}


for case in ('duplicate', 'other', 'bulk'):
    print(json.dumps(dict(case=case, checks=run(20, case, 'checks'), v19=run(19, case, False),
                          v20=run(20, case, False), v20_direct=run(20, case, True))))
