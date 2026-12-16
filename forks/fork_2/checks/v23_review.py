"""Offline v23 review checks, using the v22 fixtures and a scripted reviewer.

The v22 brown-cardigan test required buying a known color mismatch to
generate a repricing event. Split it into an immediate block and a valid
first attempt followed by the same repricing and a fresh color observation.
"""
import argparse
from pathlib import Path
import runpy


def check_review(lib, agent):
    a, b, c = lib['A'], lib['B'], lib['C']
    make, garment, read = lib['build'], lib['garment'], lib['read']
    blue = lib['FACTS']
    for reviewed in (False, True):
        for pick in ('cheapest', 'most', 'least', 'any'):
            length = '15 inches' if pick == 'least' else '25 inches'
            goods = [garment(a, 100), garment(b, 75, attributes={**blue, 'length': length})]
            ep, store, prompts = make(agent, goods, {'ok': True})
            ep.items[0].pick = ep.brief['pick'] = pick
            ep.brief['pick_measure'] = 'length'
            ep.request = 'Buy ' + {'any': 'a', 'most': 'the longest', 'least': 'the shortest',
                                   'cheapest': 'the cheapest'}[pick] + ' wool scarf.'
            if reviewed:
                ep.check_cart()
            ep.finish()
            target, price = (a, 100) if pick == 'any' else (b, 75)
            paid = [call for call in store.calls if call.startswith('checkout')]
            yield f'complete repair {pick}, prior review {reviewed}', (
                len(prompts) == int(reviewed) and not ep.model_rows and not store.messages
                and store.ended and store.ended[0] == 'bought'
                and {i: q for i, q in store.ended[1].items() if q} == {target: 1}
                and paid == [f'checkout {price}'])

    goods = [garment(a, 100, in_stock=1), garment(b, 110, in_stock=3)]
    ep, store, prompts = make(agent, goods, {'ok': True}, quantity=2)
    ep.request = 'Buy two of the cheapest wool scarf in stock.'
    ep.check_cart()
    ep.finish()
    yield 'replace a shortage with two available units', (
        len(prompts) == 1 and store.calls == [f'{b}=2', f'{a}=0', 'checkout 220']
        and store.ended == ('bought', {a: 0, b: 2}))

    ep, store, prompts = make(agent, [garment(a, 100)], {'ok': True}, needs=('color: blue',))
    ep.request = 'Buy a blue scarf.'
    ep.check_cart()
    assert not ep.purchase_hold()
    read(ep, store, a, attributes={'material': 'wool'})
    assert ep.purchase_hold()
    read(ep, store, a, attributes=blue)
    ep.bare_finish()
    yield 'lost and restored proof of a requirement', (
        store.calls == ['open_item', 'open_item', 'checkout 100'] and len(prompts) == 1)

    for form, alias, should_hold in [('cans', 'single', False), ('bottles', 'single', False),
                                     ('jars', 'single', True), ('cans', 'multipack', True)]:
        need = 'pack type: one bottle or one can, not a multipack'
        facts = {'pack type': 'single', 'pack_type': alias, 'packaging type': form}
        row = dict(lib['listing'](a, 'Juices', 100, facts), title='Fruit juice')
        ep, store, prompts = lib['checks']['make_episode'](
            *agent, [row], [('juice', 'Juices', 1, [need])], [(a, 1)], {'ok': True})
        ep.request = 'Buy one bottle or one can of juice, not a multipack.'
        ep.check_cart()
        held = bool(ep.purchase_hold())
        ep.bare_finish()
        yield f'pack and container evidence {form}, {alias}', (
            held == should_hold and store.ended == (('declined', {}) if held else ('bought', {a: 1})))

    for event in ('stock', 'declined basket', 'refused write', 'different item', 'different shelf'):
        ep, store, prompts = make(agent, [garment(a, 100), garment(b, 75)], {'ok': True})
        ep.check_cart()
        assert ep.purchase_hold() and not store.calls
        if event == 'stock':
            read(ep, store, b, in_stock=False)
        elif event == 'declined basket':
            ep.refused_orders.add(((b, 1),))
        elif event == 'refused write':
            ep.proven_refused.add(b)
        elif event == 'different item':
            read(ep, store, b, title='Clasp for scarf')
        else:
            read(ep, store, b, category='Hats', title='Wool hat')
        ep.bare_finish()
        yield f'clear obsolete rival {event}', (
            store.ended == ('bought', {a: 1}) and store.calls[-1] == 'checkout 100' and len(prompts) == 1)

    ep, store, prompts = make(agent, [garment(a, 100), garment(b, 75), garment(c, 80)], {'ok': True})
    ep.check_cart()
    assert ep.purchase_hold()
    read(ep, store, b, price=130)
    assert ep.purchase_hold()
    read(ep, store, c, price=100)
    ep.bare_finish()
    yield 'clear two independent rivals in turn', (
        len(prompts) == 1 and store.calls == ['open_item', 'open_item', 'checkout 100'])

    for requirements, stock in [(('color: red',), 2), (('color: blue',), 1), (('color: blue',), 2)]:
        ep, store, prompts = make(agent, [garment(a, 100, in_stock=stock)], {'ok': True},
                                  needs=requirements, quantity=2)
        ep.request = f'Buy two {requirements[0].split()[-1]} wool scarves.'
        ep.bare_finish()
        valid = stock == 2 and 'blue' in requirements[0]
        yield f'forced, {requirements}, stock {stock}', (not prompts and not ep.model_rows and
             store.calls == (['checkout 200'] if valid else ['end_without_buying']))

    ep, store, prompts = make(agent, [garment(a, 100), garment(b, 75)], {'ok': True})
    ep.check_cart()
    store.refuse_writes.append((b, 'add'))
    ep.finish()
    yield 'definite replacement refusal releases the remaining valid item', (
        store.calls == [f'{b}=1 refused', 'checkout 100'] and store.ended == ('bought', {a: 1})
        and b in ep.proven_refused and len(prompts) == 1)


def late_color(lib, agent, first):
    held = lib['held']
    listing = lib['listing']
    cap = 'price: at most 120'
    initial = dict(listing(held, 'Cardigans', 90, {'material': 'wool', 'color': 'blue'}), title='Wool cardigan')
    verdict = dict(ok=False, problems=[f'{held} has an excessive price.', f'{held} has brown color, not blue.'],
                   about=[cap, 'color: blue'], better=[])
    ep, store, prompts = lib['checks']['make_episode'](
        *agent, [initial], [('cardigan', 'Cardigans', 1, ['color: blue', cap])], [(held, 1)], verdict)
    ep.request = 'Buy one blue cardigan for at most 120.'
    store.events.append(('price', held, first))
    assert ep.act(ep.roles['buy'], {}) and not ep.finished
    lib['read'](ep, store, held, attributes={'material': 'wool', 'color': 'brown'})
    ep.act(ep.roles['cart_view'], {})
    ep.check_cart()
    key = ep.check_key([held])
    store.listings[held]['price'] = 100
    ep.act(ep.roles['cart_view'], {})
    ep.check_cart()
    assert ep.review_price(held, 1, cap, {held: 1}, True)['state'] == 'refuted'
    assert not ep.checkout_quote_pending and ep.check_key([held]) == key
    assert ep.purchase_hold() and len(prompts) == 1
    ep.bare_finish()
    return (store.ended == ('declined', {}) and
            [x for x in store.calls if x.startswith('checkout')] == ['checkout 90 refused (price)'])


def legacy(lib, agent, archive):
    for listed in (100, 150):
        for price in (100, 150):
            yield f'catalog {listed}, transaction {price}', lib['discovery'](*agent, listed, price)
    for first in (100, 150):
        for last in (100, 150):
            yield f'blue price {first} to {last}', lib['veto'](*agent, first, last, 'blue')
        yield f'brown after initial attempt, price {first} to 100', late_color(lib, agent, first)
    for amount, unit, expected in [(0.75, 'USD', True), (1.50, 'USD', False), (0.75, 'EUR', False)]:
        garment = lib['garment']
        goods = [garment(lib['A'], 100), garment(lib['B'], amount, currency=unit)]
        ep, store, prompts = lib['build'](agent, goods, lib['CLAIM'], unit='US cents')
        ep.check_cart()
        ordered = lib['checks']['checkout'](ep, store, 'act')
        yield f'100 cents versus {amount} {unit}', lib['shown'](prompts[0]) == expected and ordered != expected
    yield from lib['cache_cases'](agent)
    yield from lib['identity_cases'](agent)
    yield from lib['original_cases'](agent, archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--checkout-results', type=Path)
    args = parser.parse_args()
    checks = Path(__file__).resolve().parent
    if not (checks / 'v22_cart_review_repair.py').is_file():
        checks = Path('forks/fork_2/checks')
    lib = runpy.run_path(str(checks / 'v22_cart_review_repair.py'))
    agent = lib['fixture']['load'](str(args.source.resolve()))
    rows = [*legacy(lib, agent, args.checkout_results), *check_review(lib, agent)]
    for name, result in rows:
        print('PASS' if result else 'FAIL', name)
    print(f'{sum(bool(ok) for _, ok in rows)}/{len(rows)} passed')
    return int(any(not ok for _, ok in rows))


if __name__ == '__main__':
    raise SystemExit(main())
