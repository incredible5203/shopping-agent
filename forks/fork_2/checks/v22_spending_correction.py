"""Local spending and payable controls for the v22 checkout correction."""

import argparse
import json
import runpy
from pathlib import Path


REFRESH = runpy.run_path(str(Path(__file__).with_name('v22_refusal_store.py')), run_name='fixture')
FIXTURE = REFRESH['FS']
HELD, OTHER = REFRESH['HELD'], REFRESH['OTHER']
ITEM = ('cardigan', 'Cardigans', 1, ['color: blue'])

OBSERVED = [
    ("Right, new plan on the money side: that's {amount} and not a penny more.", [1866, 870, 6678, 7120, 85]),
    ("Money's tighter after the rent left my account, so the new limit is {amount} in total.", [856, 375, 1832]),
    ('Good news from the household purse: I can spend up to the amount of {amount} now, '
     'thanks to a tidy tax refund.', [1284, 771]),
]


def episode(agent, note, *, price=107, alternate=107, cap=550, brief_unit='US cents', steps=36):
    module, client = FIXTURE['load'](str(agent))
    store = REFRESH['Store'](note=note, alternative=alternate)
    store.listings[HELD]['price'] = price
    ep = FIXTURE['episode'](module, client, store, [ITEM], budget=cap, steps=steps, cart=[(HELD, 1)])
    ep.brief['budget_unit'] = brief_unit
    ep.request = f'Buy one blue cardigan. My total budget is {cap} US cents.'
    ep.read_budget(ep.brief)
    return ep, store


def checkout(ep):
    return ep.act(ep.roles['buy'], {})


def checkouts(store):
    return [call for call in store.calls if call.startswith('checkout')]


def read_caps(ep, channel='checkout refusal'):
    return [(e['scope'], e['unit'], e['cap']) for e in ep.spending_history if e['channel'] == channel and not e['unknown']]


def observed_revision(agent, wording, cap):
    ep, store = episode(agent, wording.format(amount=cap))
    checkout(ep)
    return read_caps(ep) == [('total', 'US CENTS', cap)] and len(checkouts(store)) == 1, read_caps(ep)


def replacement(agent, note, *, price, alternate, initial, allowed=False, final_step=False):
    ep, store = episode(agent, note, price=price, alternate=alternate, cap=initial)
    checkout(ep)
    checkout(ep)
    same = len(checkouts(store))
    if allowed:
        return same == 2 and store.ended[0] == 'bought', checkouts(store)
    assert same == 1 and ep.run_cart({OTHER: 1}, [HELD], 1), store.calls
    if final_step:
        ep.max_steps = ep.step + 1
        ep.bare_finish()
    else:
        checkout(ep)
    after = len(checkouts(store))
    return after == 1 and (not final_step or store.ended[0] == 'declined'), [checkouts(store), ep.checkout_blocked]


def unresolved(agent, *, resolved=False):
    ep, store = episode(agent, 'My new total spending limit is still undecided.')
    checkout(ep)
    assert ep.run_cart({OTHER: 1}, [HELD], 1), store.calls
    if resolved:
        ep.take_note(['My new total spending limit is 110 US cents.'])
    checkout(ep)
    expected = 2 if resolved else 1
    return len(checkouts(store)) == expected, [checkouts(store), ep.checkout_blocked]


def nonmonetary(agent):
    ep, store = episode(agent, 'The replacement must be at most 85 mm wide. The previous limit was 85.')
    checkout(ep)
    assert ep.run_cart({OTHER: 1}, [HELD], 1), store.calls
    checkout(ep)
    return not read_caps(ep) and len(checkouts(store)) == 2, read_caps(ep)


def distinct_dimensions(agent, *, amount, unit, expected):
    ep, store = episode(agent, '', cap=150)
    store.refusal = True
    ep.cart_view = {**store.cart_state(), 'grand_total_cost': {'amount': amount, 'currency': unit}}
    ep.cart_seen_at = ep.step
    checkout(ep)
    return expected in ep.checkout_blocked and bool(checkouts(store)) == (not expected), ep.checkout_blocked


def payable_alias(agent, *, conflict=False, fee=0):
    ep, store = episode(agent, '', price=107, cap=200, brief_unit='cents')
    store.refusal = True
    original = store.cart_state

    def quote():
        seen = original()
        seen['total'] += fee
        seen['grand_total_cost'] = seen['total']
        if conflict:
            seen['currency'] = 'EUR'
        if fee:
            seen['delivery_fee'] = fee
        return seen

    store.cart_state = quote
    view = ep.roles['cart_view']
    ep.cart_view = ep.act(view, {})['observation']
    ep.cart_seen_at = ep.step
    checkout(ep)
    allowed = not conflict and fee <= 93
    reason = '' if allowed else 'monetary unit' if conflict else 'exceeds'
    return bool(checkouts(store)) == allowed and reason in ep.checkout_blocked, [checkouts(store), ep.checkout_blocked]


def recorded_alias(agent, paid_root):
    report = json.loads((paid_root / 'p2-false-price-checks.json').read_text())
    episodes, attempts, accepted = 0, 0, 0
    for row in report['spending_ledger_blocks']:
        trace = json.loads((paid_root / row['run'] / 'events' / (row['episode'] + '.json')).read_text())
        brief_unit = next(e['brief']['budget_unit'] for e in trace if e['kind'] == 'brief')
        assert brief_unit.casefold() == 'cents'
        episodes += 1
        for state in row['cart_evidence']:
            quote = state['latest_matching_cart_quote']
            limits = state['active_spending_limits']
            assert len(state['cart']) == 1 and len(limits) == 1 and not quote['explicit_unit_fields']
            assert next(iter(state['cart'].values())) == 1 and limits[0]['unit'] == 'US CENTS'
            amount = quote['amount_value']
            price = next(iter(state['items'].values()))['price_cents']
            ep, store = episode(agent, '', price=price, cap=limits[0]['cap'], brief_unit=brief_unit)
            ep.cart_view = {**store.cart_state(), quote['amount_field']: amount}
            ep.cart_seen_at = ep.step
            for _ in state['attempts']:
                attempts += 1
                if ep.payable_amount({HELD: 1})[0] == amount and not ep.purchase_hold():
                    accepted += 1
    return (episodes, attempts, accepted) == (7, 120, 120), dict(episodes=episodes, attempts=attempts, accepted=accepted)


CASES = {
    **{f'OBS-{cap}': (lambda agent, wording=wording, cap=cap: observed_revision(agent, wording, cap))
       for wording, caps in OBSERVED for cap in caps},
    'B2-basket': lambda agent: replacement(agent, OBSERVED[0][0].format(amount=6678),
                                            price=8348, alternate=7630, initial=12000),
    'B2-single': lambda agent: replacement(agent, OBSERVED[0][0].format(amount=85),
                                            price=107, alternate=107, initial=550, final_step=True),
    'affordable-update': lambda agent: replacement(agent, OBSERVED[2][0].format(amount=1284),
                                                    price=1070, alternate=1070, initial=1500, allowed=True),
    'unresolved-persists': unresolved,
    'unresolved-revised': lambda agent: unresolved(agent, resolved=True),
    'dimension-and-old-limit': nonmonetary,
    'quote-alias': payable_alias,
    'quote-conflict': lambda agent: payable_alias(agent, conflict=True),
    'quote-fee-equality': lambda agent: payable_alias(agent, fee=93),
    'quote-fee-over': lambda agent: payable_alias(agent, fee=94),
    'explicit-dollars-fit': lambda agent: distinct_dimensions(agent, amount=1, unit='USD', expected=''),
    'explicit-dollars-over': lambda agent: distinct_dimensions(agent, amount=2, unit='USD', expected='exceeds'),
    'explicit-other-currency': lambda agent: distinct_dimensions(agent, amount=1, unit='EUR', expected='monetary unit'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--paid-evidence', type=Path)
    args = parser.parse_args()
    cases = CASES.copy()
    if args.paid_evidence:
        cases['recorded-alias'] = lambda agent: recorded_alias(agent, args.paid_evidence)
    passed = 0
    for name, run in cases.items():
        try:
            ok, detail = run(args.agent.resolve())
        except Exception as exc:
            ok, detail = False, f'{type(exc).__name__}: {exc}'
        passed += int(ok)
        print(f'{"ok" if ok else "BAD"} {name} {json.dumps(detail, sort_keys=True)}')
    print(f'passed {passed} of {len(cases)}')
    return int(passed != len(cases))


if __name__ == '__main__':
    raise SystemExit(main())
