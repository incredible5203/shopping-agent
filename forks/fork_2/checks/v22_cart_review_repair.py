"""Offline v22 comparison checks for prices, discovery, eligibility, and cached reviews.

Run with a candidate path and optional --checkout-results directory.
The original ten synthetic checks and archived AE checkpoint are included.
"""
import argparse
from pathlib import Path
import runpy

fork = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(fork / 'analysis/v22-plan/audit_review_preservation.py'))
checks = audit['CHECKS']
fixture = checks['FIXTURE']
listing = fixture['LIB']['listing']
held, other = checks['COAT'], checks['OTHER']


def discovery(module, client, listed, transaction):
    facts = {'material': 'wool', 'color': 'blue'}
    current = dict(listing(held, 'Cardigans', 90, facts), title='Wool cardigan')
    rival = dict(listing(other, 'Cardigans', 120, facts), title='Blue wool cardigan')
    ep, store, prompts = checks['make_episode'](
        module, client, [current, rival], [('cardigan', 'Cardigans', 1, ['material: wool'])], [(held, 1)],
        {'ok': True})
    ep.request = 'Buy the cheapest wool cardigan.'
    ep.items[0].pick = ep.brief['pick'] = 'cheapest'
    store.events.append(('price', held, transaction))
    assert ep.act(ep.roles['buy'], {}) and not ep.finished
    original = store.respond

    def stale_offer(body):
        reply = original(body)
        if body['action']['name'] == 'open_item':
            reply['observation'] = dict(reply['observation'], price=listed)
        return reply

    store.respond = stale_offer
    ep.act(ep.roles['cart_view'], {})
    reread = ep.act(ep.roles['open'], {'item_id': held})
    ep.observe(ep.roles['open'], reread['observation'])
    lines = owners = {held: 1}
    candidates = ep.review_alternatives(lines, owners, [other])
    assert other in candidates
    result = ep.review_objective(lines, owners, [other], candidates, True)
    ep.check_cart()
    assert len(prompts) == 1
    visible = other in prompts[0].partition('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[2]
    assert ep.price_of(held) == listed and ep.line_payment(held, lines)[0] == transaction
    assert not ep.checkout_quote_pending and ep.checkout_quote_checked is not None
    planned = other in ep.check_prompt(True, [held])[1].partition('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[2]
    ep.late_fit(True)
    late = next(e for e in reversed(ep.trace) if e['kind'] == 'late_fit')['named']
    refused = {}
    ep.refuse_swap([held], other, True, [], refused, 'add')
    return ((other in late.get(held, [])) == (transaction > 120) and bool(refused) == (transaction < 120)
            and visible == (transaction > 120) == (result['state'] == 'confirmed')
            and planned == (listed > 120))


def veto(module, client, first, second, color):
    facts = {'material': 'wool', 'color': color}
    current = dict(listing(held, 'Cardigans', 90, facts), title='Wool cardigan')
    cap = 'price: at most 120'
    complaints = [f'{held} has an excessive price.']
    about = [cap]
    if color == 'brown':
        complaints.append(f'{held} has brown color, not blue.')
        about.append('color: blue')
    ep, store, prompts = checks['make_episode'](
        module, client, [current], [('cardigan', 'Cardigans', 1, ['color: blue', cap])], [(held, 1)],
        {'ok': False, 'problems': complaints, 'about': about, 'better': []})
    ep.request = 'Buy one blue cardigan for at most 120.'
    store.events.append(('price', held, first))
    assert ep.act(ep.roles['buy'], {}) and not ep.finished
    ep.act(ep.roles['cart_view'], {})
    ep.check_cart()
    old = ep.check_key([held])
    store.listings[held]['price'] = second
    ep.act(ep.roles['cart_view'], {})
    ep.check_cart()
    lines = {held: 1}
    new = ep.check_key([held])
    price = ep.review_price(held, 1, cap, lines, True)
    reason = ep.purchase_hold()
    ordered = checks['checkout'](ep, store, 'act')
    assert old == new and len(prompts) == 1 and not ep.checkout_quote_pending
    assert price['state'] == ('confirmed' if second > 120 else 'refuted')
    expected = color == 'blue' and second <= 120
    orders = [call for call in store.calls if call.startswith('checkout')]
    return (ordered == expected and bool(reason) != expected
            and orders == ['checkout 90 refused (price)'] + ([f'checkout {second}'] if expected else []))


A, B, C = 'p-scarf', 'p-winter', 'p-silk'
FACTS = {'material': 'wool', 'color': 'blue', 'size': 'medium', 'length': '20 inches'}
CLAIM = {'ok': False, 'problems': [f'{B} is a cheaper fitting listing than {A}.'], 'about': [''], 'better': [B]}


def garment(ident, price, **fields):
    row = listing(ident, 'Scarves', price, dict(FACTS))
    return dict(row, **{'title': ('Wool scarf' if ident == A else 'Natural wool scarf'), **fields})


def build(agent, listings, reply, needs=('material: wool',), quantity=1, **kw):
    ep, store, prompts = checks['make_episode'](*agent, listings, [('scarf', 'Scarves', quantity, list(needs))],
                                                [(A, quantity)], reply, **kw)
    ep.request = 'Buy the cheapest wool scarf.'
    ep.items[0].pick = ep.brief['pick'] = 'cheapest'
    return ep, store, prompts


def read(ep, store, ident, **fields):
    store.listings[ident].update(fields)
    seen = ep.act(ep.roles['open'], {'item_id': ident})
    ep.observe(ep.roles['open'], seen['observation'])


def shown(prompt):
    return B in prompt.partition('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[2]


def payment_cases(agent):
    for listed in (100, 150):
        for price in (100, 150):
            yield f'catalog {listed}, transaction {price}', discovery(*agent, listed, price)
    for first, last, color in [(100, 100, 'blue'), (100, 150, 'blue'), (150, 100, 'blue'), (150, 150, 'blue'),
                               (100, 100, 'brown'), (150, 100, 'brown')]:
        yield f'price veto {first} to {last}, {color}', veto(*agent, first, last, color)
    for amount, unit, expected in [(0.75, 'USD', True), (1.50, 'USD', False), (0.75, 'EUR', False)]:
        ep, store, prompts = build(agent, [garment(A, 100), garment(B, amount, currency=unit)], CLAIM, unit='US cents')
        ep.check_cart()
        ordered = checks['checkout'](ep, store, 'act')
        yield f'compare 100 cents to {amount} {unit}', shown(prompts[0]) == expected and ordered != expected


def cache_cases(agent):
    for mode, change, reject in [
            ('ok', {}, False), ('ok', {'price': 75}, True), ('unknown', {}, False),
            ('unknown', {'in_stock': True}, True), ('fresh', {}, True),
            ('fresh', {'in_stock': False}, False), ('unrelated', {'price': 25}, False),
            ('material', {'attributes': FACTS}, True), ('ok', {'price': 110}, False)]:
        rival = garment(B, 120 if mode in ('ok', 'unrelated') else 75)
        if mode == 'unknown':
            del rival['in_stock']
        if mode == 'material':
            rival['attributes'] = {**FACTS, 'material': 'nylon'}
        verdict = CLAIM if mode in ('fresh', 'unknown') else {'ok': True}
        ep, store, prompts = build(agent, [garment(A, 100), rival, garment(C, 200, category='Hats', title='Wool hat')],
                                   verdict)
        ep.check_cart()
        before = ep.version
        target = C if mode == 'unrelated' else B
        for _ in range(2):
            read(ep, store, target, **change)
            ep.check_cart()
        bought = checks['checkout'](ep, store, 'act')
        yield f'cached {mode} with {change}', (
            bought != reject and ep.version == before and not store.messages and len(prompts) == 1
        )

    for normal_review in (True, False):
        ep, store, prompts = build(agent, [garment(A, 100), garment(B, 120)], {'ok': True})
        ep.check_cart()
        read(ep, store, B, price=75)
        if normal_review:
            ep.check_cart()
        first = ep.purchase_hold()
        read(ep, store, B, price=125)
        ordered = checks['checkout'](ep, store, 'act')
        yield f'reverse new veto with second check {normal_review}', (
            bool(first) and ordered and len(prompts) == 1 and store.calls == ['open_item', 'open_item', 'checkout 100']
        )

    for changed, before in [(False, False), (True, False), (True, True)]:
        ep, store, prompts = build(agent, [garment(A, 100), garment(B, 75), garment(C, 150)], CLAIM)

        def heavy(_limit, _lead, prompt):
            ep.judged_by = agent[0].HEAVY
            prompts.append(prompt)
            return CLAIM

        ep.judged_check = heavy
        ep.check_cart()
        assert ep.run_cart({B: 1}, [A], 1)
        if not before:
            ep.check_cart()
            assert any(e['kind'] == 'named_cart_kept' for e in ep.trace)
        read(ep, store, C, price=50 if changed else 150)
        ep.check_cart()
        bought = checks['checkout'](ep, store, 'act')
        yield f'named promotion, third rival improves {changed} before {before}', (
            bought != changed and len(prompts) == 1
        )

    for stock in (1, 2):
        ep, store, prompts = build(agent, [garment(A, 100, in_stock=3), garment(B, 120)], {'ok': True}, quantity=2)
        ep.check_cart()
        read(ep, store, A, in_stock=stock)
        bought = checks['checkout'](ep, store, 'act')
        yield f'held quantity two, stock changed to {stock}', bought == (stock >= 2)

    for target, color in [(A, 'brown'), (B, 'brown'), (A, 'blue')]:
        ep, store, prompts = build(agent, [garment(A, 100), garment(B, 120)], {'ok': True}, needs=('color: blue',))
        ep.check_cart()
        read(ep, store, target, attributes={**FACTS, 'color': color})
        bought = checks['checkout'](ep, store, 'act')
        yield f'changed color {target} {color}', bought == (target == B or color == 'blue')


def identity_cases(agent):
    for name, shelf, title, allowed in [
            ('belt', 'Belts', 'Wool belt in blue', True),
            ('belt', 'Belts', '[Offer] Wool belt medium', True),
            ('belt', 'Belts', 'Blue wool belt buckle', False),
            ('belt', 'Belts', 'Replacement buckle for a wool belt', False),
            ('belt and hat set', 'Belt and Hat Sets', 'Blue wool belt', False),
            ('belt and hat', 'Belt and Hat', 'Blue wool belt', False),
            ('belts and hats', 'Belts and Hats', 'Blue wool hat', True),
            ('belt or hat', 'Belts and Hats', 'Blue wool belt', True),
            ('belts and hats', 'Belts and Hats', 'Blue wool hat stand', False)]:
        ep, store, prompts = checks['make_episode'](*agent,
            [garment(A, 100, category=shelf, title=name), garment(B, 75, category=shelf, title=title)],
            [(name, shelf, 1, ['material: wool'])], [(A, 1)], CLAIM)
        ep.items[0].pick = ep.brief['pick'] = 'cheapest'
        ep.request = 'Buy the cheapest ' + name + '.'
        ep.check_cart()
        bought = checks['checkout'](ep, store, 'act')
        yield f'{name} via {title}', bought != allowed and shown(prompts[0]) == allowed

    for qty, count, actionable in [(2, 1, False), (2, True, False), (2, 2, True), (1, None, False)]:
        rival = garment(B, 75, in_stock=count)
        if count is None:
            del rival['in_stock']
        ep, store, prompts = build(agent, [garment(A, 100, in_stock=qty), rival], CLAIM, quantity=qty)
        ep.check_cart()
        bought = checks['checkout'](ep, store, 'act')
        yield f'quantity {qty}, stock {count}', (
            bought != actionable and not (type(count) is int and count < qty and shown(prompts[0]))
            and not any('named_cart_kept' == e['kind'] for e in ep.trace)
        )


def original_cases(agent, checkout_results):
    for case in audit['scenarios']():
        result = audit['outcome'](*agent, case)
        stock, qty, rival = case[4], case[5], case[7]
        unknown = stock is None or (stock is True and qty > 1)
        passed = not result['veto'] if unknown else (
            result['correct'] and result['veto'] == result['rival_in_prompt'] == rival)
        yield case[0], passed
    yield 'unproved material fallback', audit['fallback_prompt'](*agent)['rival_in_prompt']
    if checkout_results:
        event = audit['archived_case'](checkout_results, *agent)
        yield 'archived AE step 20', (
            event['veto'] and event['rival_in_prompt'] and event['store_calls'][-1:] == ['checkout 3199']
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--checkout-results', type=Path)
    args = parser.parse_args()
    agent = fixture['load'](str(args.agent.resolve()))
    cases = [*payment_cases(agent), *cache_cases(agent), *identity_cases(agent),
             *original_cases(agent, args.checkout_results)]
    for name, passed in cases:
        print('PASS' if passed else 'FAIL', name)
    print(f'{sum(bool(ok) for _, ok in cases)}/{len(cases)} passed')
    return int(any(not ok for _, ok in cases))


if __name__ == '__main__':
    raise SystemExit(main())
