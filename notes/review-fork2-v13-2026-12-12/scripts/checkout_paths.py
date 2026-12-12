"""Paired checkout, recovery, and re-cart witnesses on small synthetic shelves."""

from pathlib import Path
import runpy
import json

BASE = Path(__file__).resolve().parents[3] / 'forks/fork_2'
FIX = runpy.run_path(str(BASE / 'checks/finish.py'), run_name='lib')
L = FIX['listing']
CHEAP, OTHER = 'p-h10001', 'p-h10002'
NEED = [('hoodie', 'Hoodies', 1, ['color: black'])]


def call(ep, name, args):
    row = {'id': 'case', 'function': {'name': name, 'arguments': json.dumps(args)}}
    return ep.call_reply([row], 0, row, {})


def setup(agent, client, mode='title', other='red', cart=CHEAP, pick='any'):
    facts = {'material': 'cotton', 'fit': 'loose'}
    if mode != 'title':
        facts['color'] = mode
    text = 'black' if mode == 'title' else mode
    cheap = L(CHEAP, 'Hoodies', 900, facts)
    cheap['title'] = f'Cotton hoodie in {text} with a loose fit and long sleeves'
    facts = {'material': 'wool', 'fit': 'regular'}
    if other:
        facts['color'] = other
    shelf = [cheap, L(OTHER, 'Hoodies', 1200, facts)]
    ep, shop = FIX['episode'](agent, client, shelf, NEED, budget=2000, pick=pick,
                              cart=[(cart, 1)] if cart else [])
    ep.request = 'Buy one black hoodie.' if pick == 'any' else 'Buy the cheapest black hoodie.'
    return ep, shop


def paired(agent, client, route, mode='title', other='red'):
    swap = route == 'late'
    cart = {'late': OTHER, 'empty': None, 'review': None}.get(route, CHEAP)
    ep, shop = setup(agent, client, mode, other, cart, 'cheapest' if swap else 'any')
    ep.max_steps = ep.step + (3 if route in ('buy', 'refuse', 'late', 'review') else 20)
    ep.no_credit = False
    ep.judged_check = lambda *args: {'ok': True}
    before = len(shop.calls)
    result = dict(route=route, value=mode, other=other,
                  ruled=bool(ep.ruled_out(CHEAP, 1)), proven=ep.line_proven(CHEAP, 1),
                  sound=ep.cart_sound(), steps=ep.left())
    if route == 'buy':
        call(ep, 'checkout', {})
    elif route == 'refuse':
        call(ep, 'end_without_buying', ep.brief['refuse_args'])
    elif route == 'late':
        assert CHEAP in ep.late_cheaper_fits(1, [OTHER], 1200, OTHER)
        result['held'] = ep.plan_holds({CHEAP: 1})
        ep.late_fit(anytime=True)
        result['checked_ok'] = ep.verdicts.get(ep.check_key([CHEAP]))
    elif route == 'review':
        # Reproduce the state after a positive audit and confirmation.
        ep.lead_items = {'1': [CHEAP]}
        ep.confirmed = CHEAP
        ep.leads = [CHEAP]
        call(ep, 'end_without_buying', ep.brief['refuse_args'])
    else:
        ep.finish()
    result.update(calls=shop.calls[before:], end=shop.ended,
                  trace=[entry['kind'] for entry in ep.trace if entry['kind'] not in ('llm_fail', 'audit_records')])
    return result


def negative_check(agent, client, route, mode):
    # Both cases receive the same negative check. Only the red one is contradicted.
    ep, shop = setup(agent, client, mode, 'black' if mode == 'red' else 'red')
    ep.max_steps = ep.step + 3
    ep.no_credit = False
    ep.judged_check = lambda *args: {'ok': False, 'problems': ['Wrong color.'],
                                     'about': ['color: black'], 'better': [OTHER]}
    before = len(shop.calls)
    key = ep.check_key([CHEAP])
    call(ep, 'checkout', {})
    assert not ep.finished and ep.verdicts.get(key) is False and len(shop.calls) == before
    if route == 'retry':
        call(ep, 'checkout', {})
    else:
        ep.finish()
    return dict(route=route, value=mode, prior_check=ep.verdicts.get(key),
                calls=shop.calls[before:], end=shop.ended, trace=[e['kind'] for e in ep.trace])


def recart(agent, client, first):
    ep, shop = setup(agent, client, 'red', 'black')
    ep.max_steps = ep.step + 5
    before = len(shop.calls)
    if first:
        call(ep, 'checkout', {})
    subtotal = len(shop.calls)
    for _ in range(3):
        call(ep, 'cart_set', {'item_id': CHEAP, 'quantity': 1})
    return dict(route='recart', initial_checkout=first, prior_actions=shop.calls[before:subtotal],
                recart_actions=shop.calls[subtotal:], remaining=ep.left(), trace=[e['kind'] for e in ep.trace])


def main():
    for version in (12, 13):
        agent, client = FIX['load'](str(BASE / f'agent_v{version}.py'))

        def report(result):
            print(json.dumps(dict(version=version, **result)))

        for route in ('buy', 'refuse', 'finish', 'empty', 'late', 'review'):
            for mode, other in [('title', 'red'), ('title', None), ('black', 'red')]:
                report(paired(agent, client, route, mode, other))
        for route in ('retry', 'forced'):
            for mode in ('red', 'title'):
                report(negative_check(agent, client, route, mode))
        for first in (False, True):
            report(recart(agent, client, first))


if __name__ == '__main__':
    main()
