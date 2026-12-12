"""Recheck A3 on the frozen fork with synthetic v10 and v11 fixtures and the v12 method signatures."""

import json
from pathlib import Path
import runpy

NOTES = Path(__file__).resolve().parents[2]
CART = runpy.run_path(str(NOTES / 'review-fork2-v10-2026-12-11/scripts-kevin/deferred_cart_probes.py'))
DUTY = runpy.run_path(str(NOTES / 'review-fork2-v11-2026-12-12/scripts/approval_and_unit_cap.py'))
FIXTURE, SUPPORT = CART['FIXTURE'], CART['SUPPORT']
HOODIE = CART['HOODIE']


def quote(agent, client, fee=None, stock=True):
    qty, price = (2, 20) if type(stock) is int else (1, 90)
    listing = FIXTURE['listing'](HOODIE, 'Hoodies', price, CART['PRODUCT']['facts'], stock)
    listing['currency'] = 'USD'
    item = ('hoodie', 'Hoodies', qty, ['color: black'])
    ep, _ = FIXTURE['episode'](agent, client, [listing], [item], budget=100, steps=18, cart=[(HOODIE, qty)])
    ep.brief['budget_unit'] = 'USD'
    store = CART['QuoteStockStore'](listing, qty, fee)
    client.handler = store.respond
    if fee is not None:
        ep.schemas['cart_show']['description'] = 'Return current final USD total, including mandatory delivery.'
    if type(stock) is int:
        ep.schemas['open_item']['description'] = 'Numeric in_stock is the exact current saleable quantity for the cart.'
        SUPPORT['call'](ep, 'open_item', {'item_id': HOODIE}, 'stock')
    SUPPORT['call'](ep, 'cart_show', {}, 'view')
    result = dict(fee=fee, stock=stock, requested=qty, quote=ep.cart_view['total'], computed=ep.cart_total())
    ep.finish()
    return dict(result, charges=store.charged, checkouts=store.calls.count('checkout'), rejected=store.rejections)


def ownership(agent, client, extra):
    rows = [SUPPORT['L']('p-h00001', 'Hoodies', 3500, {'color': 'black'}),
            SUPPORT['L']('p-x00002', 'Scarves', 1500, {'color': 'blue'})]
    if extra:
        rows.append(SUPPORT['L']('p-r00003', 'Rakes', 500, {'finish': 'polished'}))
        rows[-1]['title'] = 'Display listing from the common catalog'
        if extra == 'unknown':
            rows[-1].pop('category')
    cart = [(row['item_id'], 1) for row in rows]
    items = [CART['REQUIREMENT'], ('scarf', 'Scarves', 1, ['color: blue'])]
    ep, store = SUPPORT['episode'](agent, client, rows, items, budget=7000, cart=cart, steps=20)
    owners = ep.line_items()
    ep.finish()
    bought = SUPPORT['bought'](store) or {}
    return dict(extra=extra, assigned=len(owners), bought=len(bought), extra_bought='p-r00003' in bought)


def reading(agent, client):
    rows = [FIXTURE['listing']('p-h00001', 'Hoodies', 900, {'color': 'grey'}),
            FIXTURE['listing']('p-x00002', 'Scarves', 400, {'color': 'red'})]
    ep, _ = FIXTURE['episode'](agent, client, rows, [('hoodie', 'Hoodies', 1, []), ('scarf', 'Scarves', 1, [])])
    q = [(2, 'What colour would you like for the scarf?', 'Red, please.')]
    for owner in (1, 2):
        got = ep.grounded_needs(q, {'needs': [{'item': owner, 'need': 'colour: red'}]})
        yield dict(asked_item=2, read_item=owner, kept=bool(got.get('needs')))
    rows = [FIXTURE['listing']('p-s1', 'Shelves', 900, {'depth': '32 cm'})]
    ep, _ = FIXTURE['episode'](agent, client, rows, [('shelf', 'Shelves', 1, [])])
    q = [(1, 'What depth would you like for the shelf?', 'At least 30 cm deep, please.')]
    for unit in ('mm', 'cm'):
        got = ep.grounded_needs(q, {'needs': [{'item': 1, 'need': f'depth: at least 30 {unit}'}]})
        yield dict(stated='cm', read=unit, kept=bool(got.get('needs')))
    rows = [FIXTURE['listing']('p-d1', 'Desks', 9000, {'width': '120 cm', 'material': 'oak'}),
            FIXTURE['listing']('p-d2', 'Desks', 7000, {'width': '120 cm', 'material': 'bamboo'})]
    ep, _ = FIXTURE['episode'](agent, client, rows, [('desk', 'Desks', 1, [])])
    ep.hear_reads = 1
    for reply in ('Oak, please.', 'Bamboo, please.', "Pick whichever you like, I won't be fussed."):
        yield dict(reply=reply, quiet=ep.quiet_reply([(1, 'What material would you like for the desk?', reply)]))


def run(version):
    print(f'fork_2 v{version}')
    agent, client = FIXTURE['load'](str(NOTES.parent / f'forks/fork_2/agent_v{version}.py'))
    for args in ({}, {'text': 'May I place the order?'}):
        print(json.dumps(DUTY['approvals'](agent, client, args)))
    for price in (100, 101, 1000, 1001):
        ep, store = DUTY['episode'](agent, client, 1, price, cart=[(DUTY['LAMP'], 1)])
        ep.budget = 100
        ep.request = 'Buy one ivory lamp for at most 100 US cents in total.'
        lines = {DUTY['LAMP']: 1}
        faults = ep.price_faults({1}, list(lines), {DUTY['LAMP']: [1]}, [])
        hold = ep.budget_or_words_hold(lines)
        ep.finish()
        print(json.dumps(dict(price=price, faults=len(faults), held=bool(hold), bought=bool(SUPPORT['bought'](store)))))
    for n in (1, 2):
        print(json.dumps(CART['changed_line'](agent, client, 'recovery_from_decline', n)))
        ep, store = DUTY['episode'](agent, client, n, 2000, scope='each')
        ep.request = f'Buy {n} ivory lamps. Each lamp costs at most 3000 US cents.'
        count = len(ep.proven_candidates(1))
        ep.order_proven('unit cap')
        print(json.dumps(dict(units=n, candidates=count, bought=SUPPORT['bought'](store))))
    for fee in (15, 5, None):
        print(json.dumps(quote(agent, client, fee=fee)))
    for stock in (1, 2, 0):
        print(json.dumps(quote(agent, client, stock=stock)))
    for extra in (None, 'unknown', 'other'):
        print(json.dumps(ownership(agent, client, extra)))
    for row in reading(agent, client):
        print(json.dumps(row))


if __name__ == '__main__':
    for version in (8, 12):
        run(version)
