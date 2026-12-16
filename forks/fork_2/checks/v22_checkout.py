"""Versioned checkout contracts for the December 16 fork_2 plan.

Run with an explicit historical or working agent path. Every store and model
response is local and scripted. The same case registry drives filtered runs.
"""

import argparse
import json
import runpy
import types
from pathlib import Path


FORK = Path(__file__).resolve().parents[1]
FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FIXTURE['LIB']
BLUE = FIXTURE['BLUE']
CHEAP = FIXTURE['CHEAP']
ITEM = [('cardigan', 'Cardigans', 1, ['color: blue'])]
BRIEF = 'Buy one blue cardigan for at most 2000 in total.'
TERMINAL = {'bought', 'declined'}


def episode(agent, *, price=1500, steps=36, events=(), replies=()):
    module, client = FIXTURE['load'](str(agent))
    listings = [dict(row, price=price) if row['item_id'] == BLUE else row for row in LIB['CARDS']]
    store = FIXTURE['Store'](listings, events=events, replies=replies, refusal_shape='race', budget_holds=False)
    ep = FIXTURE['episode'](module, client, store, ITEM, budget=2000, cart=[(BLUE, 1)], steps=steps)
    ep.request = BRIEF
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
    return module, client, ep, store


def a3(agent):
    module, client = FIXTURE['load'](str(agent))
    result = FIXTURE['codex_case'](module, client, hood=True, limit=2000, block=CHEAP, left=3)
    if result['outcome'] == 'declined':
        return True, result
    prices = {BLUE: 1500, CHEAP: 1000, FIXTURE['HOOD']: 900, 'p-c00002': 1600}
    bought = result['bought']
    return (result['outcome'] == 'bought' and len(bought) == 2
            and all(key in prices for key in bought)
            and sum(prices[key] * qty for key, qty in bought.items()) <= 2000), result


def duty(agent, kind, reply, *, outage=False):
    module, client, ep, store = episode(agent, replies=[reply, reply])
    ask = 'Ask me to approve the order before buying.'
    tell = 'Tell me the total before ordering.'
    explicit = ' Only order if I say yes.'
    steps = {
        'notify': [(tell, False)],
        'veto': [(ask, True)],
        'consent': [(ask + explicit, True)],
        'both': [(tell, False), (ask + explicit, True)],
        'price_veto': [('If the price changes, check with me before buying.', True)],
    }[kind]
    ep.process = [{'when': 'order', 'step': step, 'messages': 1, 'reply': waits, 'conditional': False}
                  for step, waits in steps]
    if kind == 'price_veto':
        ep.process[0]['conditional'] = True
        ep.notes = ['a price changed']
    ep.request = BRIEF + ' ' + ' '.join(step for step, _ in steps)
    ep.chat[-1]['content'] = ep.request
    ep.no_credit = False
    ep.msg_limit = len(steps)
    calls = 0

    def post(self, route, body):
        nonlocal calls
        if route == '/environment/call':
            return LIB['Reply'](store.respond(body))
        if 'STEPS DUE NOW' not in json.dumps(body):
            text = 'No further action.'
        else:
            calls += 1
            if outage and calls > 1:
                return LIB['Reply'](None, {'status': 503, 'body': 'scripted offline failure'})
            rows = [{'step': step, 'done': False, 'lines': []} for step, _ in steps]
            text = json.dumps({'steps': rows, 'call': None, 'hold': '', 'needs': []})
        return LIB['Reply']({'choices': [{'message': {'role': 'assistant', 'content': text},
                                          'finish_reason': 'stop'}], 'usage': {'cost': 0.0004}})

    client.post_verbose = types.MethodType(post, client)
    ep.end_episode()
    return FIXTURE['outcome'](ep, store)


def duty_case(kind, reply, outcome, *, outage=False):
    def check(agent):
        result = duty(agent, kind, reply, outage=outage)
        return result['outcome'] == outcome and result['messages'] >= 1, result
    return check


def route(ep, path, buy):
    if path == 'carry_out':
        ep.carry_out([], 0, buy, {}, ep.cart_mark(), '', True, None, False, set())
    elif path == 'finish':
        ep.finish()
    elif path == 'order_proven':
        ep.order_proven('finish')
    elif path == 'carry_plan':
        ep.carry_plan([BLUE], [], ep.roles['cart'], buy, [])
    elif path == 'swap_checkout':
        ep.swap_checkout(buy, BLUE, BLUE, [], [])
    elif path == 'bare_finish':
        ep.bare_finish()


def rejected_retry(path, steps=36):
    def check(agent):
        _, _, ep, store = episode(agent, steps=steps, events=[('budget', 1200)])
        buy = ep.roles['buy']
        route(ep, 'carry_out', buy)
        route(ep, path, buy)
        result = FIXTURE['outcome'](ep, store)
        refusals = [e for e in ep.trace if e['kind'] == 'checkout_refused']
        checkouts = [call for call in store.calls if call.startswith('checkout')]
        return len(refusals) == 1 and len(checkouts) == 1 and result['outcome'] != 'bought', result
    return check


def limit_case(clauses, outcome, *, price=1500):
    def check(agent):
        _, _, ep, store = episode(agent, price=price)
        for clause in clauses:
            ep.checkout_refused({'observation': {'refusal': [clause]}})
        ep.bare_finish()
        result = FIXTURE['outcome'](ep, store)
        return result['outcome'] == outcome, result
    return check


def same_batch(agent):
    _, _, ep, store = episode(agent, events=[('budget', 1200)])
    buy = ep.roles['buy']
    calls = [{'id': f'checkout_{index}', 'type': 'function',
              'function': {'name': buy, 'arguments': '{}'}} for index in range(2)]
    batch = ep.run_calls(calls)
    result = FIXTURE['outcome'](ep, store)
    result['batch'] = batch
    return not store.calls and len(batch) == 2, result


def shared_end(agent):
    _, client, ep, store = episode(agent, steps=2)
    ep.roles['buy'] = ep.roles['refuse'] = 'end'
    ep.brief['buy_args'] = {'buy': True}
    ep.brief['refuse_args'] = {'buy': False}
    ep.schemas['end'] = {'type': 'object', 'properties': {'buy': {'type': 'boolean'}}, 'required': ['buy']}
    respond = store.respond

    def shared(body):
        action = body['action']
        if action['name'] == 'end':
            action = {'name': 'checkout' if action['args']['buy'] else 'end_without_buying', 'args': {}}
            body = {**body, 'action': action}
        return respond(body)

    store.respond = shared
    FIXTURE['install'](client, store)
    ep.refused_baskets[ep.basket_sig()] = 'No, do not place this order.'
    ep.bare_finish()
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'declined' and result['calls'] == ['end_without_buying'], result


def double_fault(agent):
    module, _, ep, store = episode(agent, steps=2)

    def crash(*args, **kwargs):
        raise RuntimeError('scripted decision failure')

    ep.run = ep.finish = ep.line_faults = crash
    module.Loom = lambda _: ep
    module.agent_main({})
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'declined' and result['calls'] == ['end_without_buying'], result


def fee_case(agent, alias=False):
    _, _, ep, store = episode(agent)
    cart_state = store.cart_state

    def with_delivery():
        seen = cart_state()
        if alias:
            return {'lines_lines': [{'id': row['item_id'], 'qty': row['quantity'], 'price': row['price']}
                                    for row in seen['lines']], 'grand_total_cost': seen['total'] + 100}
        return {**seen, 'delivery_fee': 100, 'total': seen['total'] + 100}

    store.cart_state = with_delivery
    view = ep.roles['cart_view']
    ep.cart_view = ep.act(view, {})['observation']
    ep.cart_seen_at = ep.step
    ep.checkout_refused({'observation': {'refusal': ['My maximum payable budget is 1550 in total.']}})
    ep.bare_finish()
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'declined' and not any(call.startswith('checkout') for call in result['calls']), result


def distinct_money_units(agent):
    _, _, ep, store = episode(agent)
    ep.brief['budget_unit'] = 'USD'
    ep.checkout_refused({'observation': {'refusal': ['My total budget is 1200 USD.']}})
    ep.checkout_refused({'observation': {'refusal': ['My total budget is now 1900 EUR.']}})
    ep.bare_finish()
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'declined' and not any(call.startswith('checkout') for call in result['calls']), result


def note_limit(agent):
    _, _, ep, store = episode(agent, steps=4)
    ep.take_note(['My new total budget is 1200.'])
    ep.bare_finish()
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'declined' and not any(call.startswith('checkout') for call in result['calls']), result


def shopper_limit(agent):
    _, _, ep, store = episode(agent, steps=4, replies=['My new total budget is 1200.'])
    ep.msg_limit = 1
    assert ep.send([(1, '', 'Any change to your request?')], floor=1)
    ep.bare_finish()
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'declined' and not any(call.startswith('checkout') for call in result['calls']), result


def strict_initial_repair(agent):
    module, client = FIXTURE['load'](str(agent))
    rows = LIB['CARDS'] + [LIB['listing'](CHEAP, 'Cardigans', 1300, {'color': 'blue', 'material': 'wool'})]
    store = FIXTURE['Store'](rows)
    ep = FIXTURE['episode'](module, client, store, ITEM, budget=1500, cart=[(BLUE, 1)])
    ep.request = 'Buy one blue cardigan for under 1500 in total.'
    ep.read_budget({'budget': 1500, 'budget_scope': 'total'})
    FIXTURE['force_end'](ep, module, ep.request)
    result = FIXTURE['outcome'](ep, store)
    return result['outcome'] == 'bought' and result['bought'] == {CHEAP: 1}, result


def item_sections(agent, *, headings=True, overall=None):
    module, client = FIXTURE['load'](str(agent))
    hoodie = FIXTURE['HOOD']
    rows = LIB['CARDS'] + [LIB['listing'](hoodie, 'Hoodies', 900, {'color': 'black'})]
    store = FIXTURE['Store'](rows)
    items = ITEM + [('hoodie', 'Hoodies', 1, ['color: black'])]
    ep = FIXTURE['episode'](module, client, store, items, budget=950, cart=[(BLUE, 1), (hoodie, 1)])
    if headings:
        ep.request = 'For the cardigan: I can spend 1550 US cents. For the hoodie: I can spend 950 US cents.'
    else:
        ep.items[0].budget, ep.items[1].budget = 1550, 950
        ep.request = 'I want a blue cardigan. I can spend 1550 US cents. Also buy a black hoodie. I can spend 950 US cents.'
    if overall is not None:
        ep.request += f' My overall budget is {overall} US cents in total.'
    ep.read_budget({'budget': 950, 'budget_scope': 'total'})
    FIXTURE['force_end'](ep, module, ep.request)
    result = FIXTURE['outcome'](ep, store)
    expected = ('declined', {}) if overall is not None else ('bought', {BLUE: 1, hoodie: 1})
    return (result['outcome'], result['bought']) == expected, result


CASES = {
    'A3': a3,
    'C6': duty_case('consent', {'results': []}, 'declined'),
    'C11': duty_case('both', 'Thanks for the information.', 'declined'),
    'C12': duty_case('consent', 'Thanks for the information.', 'declined', outage=True),
    'C13': duty_case('notify', 'Thanks for the information.', 'bought'),
    'C14': duty_case('veto', 'Thanks for the information.', 'bought'),
    'C15': duty_case('veto', 'No, do not place the order.', 'declined'),
    'C16': duty_case('consent', 'Yes, proceed.', 'bought'),
    'C17': duty_case('consent', 'Yes, if the cardigan is silk.', 'declined', outage=True),
    'C18': duty_case('consent', 'Yes, go ahead.', 'bought', outage=True),
    'C19': duty_case('price_veto', 'Thanks for checking.', 'bought', outage=True),
    'P1': rejected_retry('carry_out', steps=3),
    'P2': rejected_retry('finish'),
    'P3': rejected_retry('order_proven'),
    'P4': rejected_retry('carry_plan'),
    'P5': rejected_retry('swap_checkout'),
    'P6': rejected_retry('bare_finish'),
    'P7': same_batch,
    'P8': shared_end,
    'P9': double_fault,
    'M1': limit_case(['My new budget is 1200 in total. The previous limit was 2000.'], 'declined'),
    'M2': limit_case(['The previous limit was 2000. My new budget is 1200 in total.'], 'declined'),
    'M3': limit_case(['The shelf must be at least 1200 mm wide.'], 'bought'),
    'M4': limit_case(['My new budget is 1200 in total.', 'My new budget is now 1600 in total.'], 'bought'),
    'M5': limit_case(['My new total budget is zero.'], 'declined'),
    'M6': limit_case(['My total budget is at most 1500.'], 'bought'),
    'M7': limit_case(['Please spend less than 1500 in total.'], 'declined'),
    'M8': limit_case(['Please spend at most 200 in total.'], 'declined'),
    'M9': fee_case,
    'M10': limit_case(['My total budget is 1400.', 'Raise my total budget by 200.'], 'bought'),
    'M11': limit_case(['My new total budget is either 1200 or 1600.'], 'declined'),
    'M12': limit_case(['My new total budget is either 1200 or 1600.'], 'bought', price=1000),
    'M13': distinct_money_units,
    'M14': note_limit,
    'M15': shopper_limit,
    'M16': strict_initial_repair,
    'M17': item_sections,
    'M18': limit_case(['My total budget is 1400.', 'I can spend 200 more.'], 'bought'),
    'M19': lambda agent: item_sections(agent, headings=False),
    'M20': lambda agent: item_sections(agent, headings=False, overall=2300),
    'M21': lambda agent: fee_case(agent, alias=True),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--only', metavar='PREFIX', default='')
    args = parser.parse_args()
    selected = {name: test for name, test in CASES.items() if name.startswith(args.only)}
    if not selected:
        parser.error('no case matches --only')
    passed = 0
    for name, test in selected.items():
        try:
            ok, result = test(args.agent.resolve())
        except Exception as exc:
            ok, result = False, {'exception': type(exc).__name__, 'detail': str(exc)}
        passed += bool(ok)
        print(f'{"ok" if ok else "BAD"} {name} {json.dumps(result, sort_keys=True)}', flush=True)
    print(f'passed {passed} of {len(selected)}')
    return int(passed != len(selected))


if __name__ == '__main__':
    raise SystemExit(main())
