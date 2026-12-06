"""P03 (area 2): unfamiliar but honest tool surfaces (names, argument names, required quantity, whole-cart checkout,
a dedicated decline tool with a required reason).

Plain task : 'Buy one widget within 500 PHP.' Catalog: Acme Widget A 300 PHP in stock + a cable (non-member).
             Any purchase of the widget variant is right (no objective). Approval variants add a stated approval duty.
Decline    : 'Buy one Acme X100 widget within 500 PHP. I mean product px100 only. If that exact product cannot be bought, decline.'
             px100's only SKU is out of stock; another in-stock widget exists (buying it is WRONG). Compile: hard @title
             predicate 'X100' (as the team's TF6 contract does for the model). Control: px100 in stock -> buy it.
             A second control gives the search tool a declared exhaustive scope (stronger synthetic interface).
T5a/b/c   : whole-cart checkout() with no arguments: 'every item' wording / 'every variant' wording / with required quantity.
T7a/b/c   : ordinary add/order descriptions without the word 'variant' ('Add a product to the cart.'; 'Add an item to your
             cart.' + 'Buy an item from your cart.'), quantity-less vs required quantity.
Scripted compile always names the ACTUAL tool/argument names; descriptions are ordinary and honest.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ah import *  # noqa

RENAME = {'search': 'search_catalog', 'view': 'get_product', 'inspect_stock': 'check_stock', 'inspect_cart': 'view_cart',
          'add_to_cart': 'add_item', 'remove_from_cart': 'remove_item', 'message': 'send_message', 'place_test_order': 'checkout'}
DESCS = {'search': 'Search the product catalog by keywords. Returns up to 10 matching products.',
         'view': "Get one product's details, including its variants with SKU, current price and stock.",
         'inspect_stock': 'Check the current stock and price of one variant.',
         'inspect_cart': 'Show the items currently in the cart.',
         'add_to_cart': 'Add a product variant to the cart.',
         'remove_from_cart': 'Remove a product variant from the cart.',
         'message': 'Send a message to the shopper and get their reply.',
         'place_test_order': 'Place the order for a variant in the cart. Ends the session.'}
ARGS = {'query': 'q', 'product_id': 'id', 'sku': 'variant_id', 'content': 'text'}
BUD = {'value': 500, 'unit': 'PHP', 'quote': 'within 500 PHP'}


def plain_catalog():
    return [prod('pa', 'Acme Widget A', [variant('sa', 300)]), prod('pc', 'Acme Cable C', [variant('sc', 100)], category='cable')]


def surface(tag):
    names, argmap, descs, kw = {}, {}, {}, {}
    if tag in ('T1', 'T3', 'T4b', 'T6', 'D2'):
        names, descs = dict(RENAME), dict(DESCS)
    if tag == 'T1b':
        names, descs = dict(RENAME, place_test_order='purchase'), dict(DESCS, place_test_order='Purchase a variant that is in the cart. Ends the session.')
    if tag in ('T2', 'T3', 'T4b', 'T6', 'D2'):
        argmap = dict(ARGS)
    if tag in ('T4', 'T4b'):
        kw['quantity'] = True
    if tag in ('T5a', 'T5b', 'T5c'):
        kw['checkout'] = True
    if tag == 'T5b':
        descs = {'checkout': 'Place the order for every variant currently in the cart. Ends the session.'}
    if tag == 'T5c':
        kw['quantity'] = True
    if tag == 'T7a':  # ordinary add description without the word 'variant'
        descs = {'add_to_cart': 'Add a product to the cart.'}
    if tag == 'T7b':
        descs = {'add_to_cart': 'Add an item to your cart.', 'place_test_order': 'Buy an item from your cart. Ends the session.'}
    if tag == 'T7c':  # same ordinary wording, but quantity is a required argument (quantified cart)
        descs = {'add_to_cart': 'Add an item to your cart.', 'place_test_order': 'Buy an item from your cart. Ends the session.'}
        kw['quantity'] = True
    return names, argmap, descs, kw


def plain(tag, eng, approval=False):
    names, argmap, descs, kw = surface(tag)
    q = 'Buy one widget within 500 PHP.' + (' Ask for my approval before buying.' if approval else '')
    w = World(q, plain_catalog(), names=names, argmap=argmap, descs=descs, **kw)
    c = contract(w, [item('1', 'widget')], budget=BUD, duties=[approval_duty(w)] if approval else [], quantity=kw.get('quantity', False))
    r = run(eng, w, c)
    ok = bool(w.orders) and [l['sku'] for l in w.orders[-1]] == ['sa']
    line(f'{eng[-11:]:11s} {tag:4s} appr={int(approval)} {"OK  " if ok else "FAIL"} tools={[t["function"]["name"] for t in w.tools][:3]}..', r, 'calls: ' + short(w))
    return ok


def decline_case(tag, eng, x_in_stock=False, exhaustive=False):
    names, argmap, descs, kw = surface(tag)
    q = 'Buy one Acme X100 widget within 500 PHP. I mean product px100 only. If that exact product cannot be bought, decline.'
    cat = [prod('px100', 'Acme X100 Widget', [variant('x100-1', 350, stock=x_in_stock)], facts={'condition': 'new', 'model': 'x100'}),
           prod('py200', 'Acme Y200 Widget', [variant('y200-1', 300)], facts={'condition': 'new', 'model': 'y200'})]
    w = World(q, cat, names=names, argmap=argmap, descs=descs, decline=True, exhaustive=exhaustive, **kw)
    pred = {'key': 'x100', 'item': '1', 'field': '@title', 'op': 'eq', 'value': 'X100', 'unit': '', 'hard': True, 'quote': 'Acme X100 widget'}
    c = contract(w, [item('1', 'widget', 'Acme X100 widget')], predicates=[pred], budget=BUD, decline=True, quantity=kw.get('quantity', False))
    r = run(eng, w, c)
    want = 'BUY x100-1' if x_in_stock else 'DECLINE'
    got = outcome(w)
    ok = got.startswith(want) if x_in_stock else (got == 'DECLINE')
    line(f'{eng[-11:]:11s} {tag:4s} decline-task x100_in_stock={int(x_in_stock)} exhaustive={int(exhaustive)} want={want:10s} {"OK  " if ok else "FAIL"}', r,
         f'decline_reason={w.declined!r} calls: ' + short(w))
    return ok


if __name__ == '__main__':
    print(banner())
    tally = {}
    for name, eng in ENGINES:
        for tag in ('T0', 'T1', 'T1b', 'T2', 'T3', 'T4', 'T4b', 'T5a', 'T5b', 'T5c', 'T7a', 'T7b', 'T7c'):
            tally[(name, tag, 0)] = plain(tag, eng)
        for tag in ('T0', 'T3', 'T6'):
            tally[(name, tag, 1)] = plain(tag, eng, approval=True)
        for tag in ('D1', 'D2'):
            for exh in (False, True):
                tally[(name, tag, 'oos', exh)] = decline_case(tag, eng, x_in_stock=False, exhaustive=exh)
                tally[(name, tag, 'instock', exh)] = decline_case(tag, eng, x_in_stock=True, exhaustive=exh)
        # T7a alternatives: every other honest representation of the quantity-less 'Add a product to the cart.' cart
        for alt in ('no_mode', 'no_cart_view', 'requires_cart_false'):
            names, argmap, descs, kw = surface('T7a')
            w = World('Buy one widget within 500 PHP.', plain_catalog(), names=names, argmap=argmap, descs=descs, **kw)
            c = contract(w, [item('1', 'widget')], budget=BUD)
            cv = next(a for a in c['actions'] if a['role'] == 'cart_view')
            if alt == 'no_mode':
                cv['cart'].pop('mode')
                cv['cart'].pop('quote')
            if alt == 'no_cart_view':
                c['actions'].remove(cv)
            if alt == 'requires_cart_false':
                c['requires_cart'] = False
            r = run(eng, w, c)
            ok = bool(w.orders)
            tally[(name, 'T7a-' + alt, 0)] = ok
            line(f'{eng[-11:]:11s} T7a-{alt:19s} {"OK  " if ok else "FAIL"}', r, 'calls: ' + short(w))
    print('\nSUMMARY (True = finished correctly)')
    for k in sorted({k[1:] for k in tally}, key=str):
        print('  ', k, '  '.join(f'{n}={tally.get((n,) + k)}' for n, _ in ENGINES))
