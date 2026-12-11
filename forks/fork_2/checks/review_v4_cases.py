"""The v4 review's reproductions, each with its right outcome (agent_v5 plan, tier A).

Wesley's v4 review (notes/review-fork2-v4-2026-12-11) reproduced eleven code findings with scripts under its
`scripts/code/` and `scripts/d5_*.py`. This check rebuilds every one of those cases on this directory's offline store
(`finish.py`) and asks for the outcome a correct agent reaches, not v4's.

- F1 (D2, C1-C4): a shopper's "no" at the approval step holds the order; the approval message is sent with two steps
  left; a held line above an "each" budget is not ordered; a refused cart change never leads to a partial checkout.
- F2 (D1 and D3, C5-C6): two items on one shelf keep their own lines; a refused add leaves the old line in the cart.
- F3 (D8, C7-C8): a union told apart by a `const` or `enum` field keeps the model's value with no fault; an enum
  under `allOf` is kept.
- F4 (D4, C9-C10): no false conflict on weights, per-unit prices, reference prices, cents in a specification or a
  delivery sentence; a legitimate whole-order total survives; a re-reading changes only budget fields, and only when
  its amounts are the request's.
- F5 (D5, C11): every true requirement in the review's cases is kept; the invented ones are dropped.

Reported, not judged: "color: black or navy" for the answer "Black." (the answer does not state the or-list), and
the two "invented" cases where the property was asked or the answer names it ("speed: quick" asked about speed,
"colour: any"). Since v6 also "size: XL" for "The size should be extra large." and "size: large" for "Size L,
please.": a need stands only when the answer states its value (Wesley's v5 review, B3), and these readers respelled
the value against HEAR's instruction to copy it word for word.

Usage: python3 -I checks/review_v4_cases.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']
APPROVAL = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True,
             'conditional': False}]
REFUSE = {'reason': 'Nothing in the store fits the request.'}


class MsgStore(LIB['Store']):
    def __init__(self, listings, reply='Yes, go ahead.', add_fail=()):
        super().__init__(listings)
        self.reply, self.add_fail, self.log = reply, set(add_fail), []

    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.log.append((name, dict(args)))
        if name == 'message_customer':
            self.step += 1
            return {'observation': {'reply': self.reply}, 'finished': False, 'step': self.step}
        if name == 'cart_set' and args.get('item_id') in self.add_fail and int(args.get('quantity', 1)) > 0:
            self.step += 1
            return {'observation': {'error': 'Out of stock: this item cannot be added to the cart.'}, 'finished': False, 'step': self.step}
        return super().respond(body)


def episode(m, client, listings, items, budget=None, scope='total', pick='any', steps=40, cart=(), process=(), reply='Yes, go ahead.', add_fail=()):
    ep, store = LIB['episode'](m, client, listings, items, budget=budget, scope=scope, pick=pick, steps=steps)
    shop = MsgStore(store.listings, reply, add_fail)
    client.handler = shop.respond
    ep.process = [dict(p) for p in process]
    ep.brief['process'] = list(process)
    if cart:
        ep.set_cart(dict(cart), 0)
    return ep, shop


def call(ep, tool, args):
    c = {'id': 'c1', 'function': {'name': tool, 'arguments': json.dumps(args)}}
    return ep.call_reply([c], 0, c, {})


def bought(shop):
    return {i: q for i, q in shop.ended[1].items() if q > 0} if shop.ended and shop.ended[0] == 'bought' else None


def f1(m, client):
    out = []
    hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
    one = [('hoodie', 'Hoodies', 1, ['color: black'])]
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=6, process=APPROVAL, reply="No, please don't order it. I've changed my mind.")
    ep.msg_limit = 3
    call(ep, 'end_without_buying', REFUSE)
    asks = [a for a in shop.log if a[0] == 'message_customer']
    out.append(('C1 the shopper says no at the approval step: no purchase, asked once', bought(shop) is None and len(asks) == 1, f'bought {bought(shop)}, asks {len(asks)}'))
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=6, process=APPROVAL)
    ep.msg_limit = 3
    call(ep, 'end_without_buying', REFUSE)
    out.append(('C1 control: the shopper says yes: the proven line is bought', bought(shop) == {'p-h1': 1}, f'bought {bought(shop)}'))
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=3, process=APPROVAL)
    ep.msg_limit = 3
    call(ep, 'end_without_buying', REFUSE)
    names = [a[0] for a in shop.log]
    ok = bought(shop) == {'p-h1': 1} and 'message_customer' in names and names.index('message_customer') < names.index('checkout')
    out.append(('C2 two steps left, approval due: the approval message comes before the checkout', ok, f'calls {names}'))
    pair = [L('p-h1', 'Hoodies', 5500, {'color': 'black', 'material': 'cotton'}), L('p-k1', 'Caps', 2000, {'color': 'black', 'material': 'cotton'})]
    two = [('hoodie', 'Hoodies', 1, ['color: black']), ('cap', 'Caps', 1, ['color: black'])]
    for scope in ('each', 'total'):
        ep, shop = episode(m, client, pair, two, budget=4000, scope=scope, cart=[('p-h1', 1), ('p-k1', 1)], steps=6)
        call(ep, 'end_without_buying', REFUSE)
        out.append((f'C3 a held hoodie at 5500 against a budget of 4000 ({scope}): not ordered', bought(shop) is None, f'bought {bought(shop)}'))
    ep, shop = episode(m, client, [L('p-h1', 'Hoodies', 5500, {'color': 'black'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey'})], one, budget=4000, scope='each', cart=[('p-h1', 1)], steps=5)
    call(ep, 'end_without_buying', REFUSE)
    out.append(('C3 a single held line above an "each" budget: not ordered', bought(shop) is None, f'bought {bought(shop)}'))
    cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
             L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 1900, {'color': 'grey', 'material': 'cotton'})]
    basket = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
    ep, shop = episode(m, client, cards, basket, budget=5000, pick='cheapest', cart=[('p-h', 1)], add_fail=['p-c'], steps=8)
    ep.order_proven('case')
    got = bought(shop)
    out.append(('C4 the cheapest cardigan cannot be added: no partial basket (the other proven cardigan, or nothing)', got is None or got == {'p-h': 1, 'p-a': 1}, f'bought {got}'))
    ep, shop = episode(m, client, cards[:3], basket, budget=5000, pick='cheapest', cart=[('p-h', 1)], add_fail=['p-c'], steps=8)
    ep.order_proven('case')
    got = bought(shop)
    out.append(('C4 the hoodie record never read, the add refused: no partial basket', got is None or len(got) == 2, f'bought {got}'))
    return out


def f2(m, client):
    out = []
    cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-b', 'Cardigans', 1200, {'color': 'red', 'material': 'wool'}),
             L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
    ep, shop = episode(m, client, cards, [('cardigan', 'Cardigans', 1, ['color: blue']), ('cardigan', 'Cardigans', 1, ['color: red'])], budget=5000, pick='cheapest', cart=[('p-a', 1), ('p-b', 1)])
    for _ in range(3):
        ep.pick_swap()
    held = {i for i, q in shop.cart.items() if q > 0}
    out.append(('C5 a blue and a red cardigan on one shelf keep their own lines', held == {'p-b', 'p-c'}, f'store cart {sorted(held)}'))
    listings = [cards[0], cards[2], L('p-h', 'Hoodies', 900, {'color': 'black'})]
    ep, shop = episode(m, client, listings, [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])], budget=5000, pick='cheapest', cart=[('p-a', 1), ('p-h', 1)], add_fail=['p-c'])
    ep.pick_swap()
    moved = [e.get('moved') for e in ep.trace if isinstance(e, dict) and e.get('kind') == 'pick_swap']
    held = {i for i, q in shop.cart.items() if q > 0}
    out.append(('C6 the cheaper add is refused: the swap reports no move and the old line stays', moved == [False] and held == {'p-a', 'p-h'}, f'moved {moved}, store cart {sorted(held)}'))
    return out


def f3(m, client):
    out = []
    R, S = m._resolved, m._shape
    add = {'type': 'object', 'properties': {'op': {'const': 'add'}, 'item_id': {'type': 'string'}, 'quantity': {'type': 'integer'}}, 'required': ['op', 'item_id']}
    rem = {'type': 'object', 'properties': {'op': {'const': 'remove'}, 'item_id': {'type': 'string'}}, 'required': ['op', 'item_id']}
    for name, schema, value, want in (
            ('C7 a nested union told apart by a const field', {'type': 'object', 'properties': {'change': {'oneOf': [add, rem]}}, 'required': ['change']},
             {'change': {'op': 'remove', 'item_id': 'p-1'}}, {'change': {'op': 'remove', 'item_id': 'p-1'}}),
            ('C7 a top-level union told apart by a const field', {'oneOf': [add, rem]}, {'op': 'remove', 'item_id': 'p-1'}, {'op': 'remove', 'item_id': 'p-1'})):
        faults = []
        got = S(value, R(schema), 'args', faults)
        out.append((name + ': "remove" stays, no fault', got == want and not faults, f'{json.dumps(got)} {faults}'))
    add2 = {'type': 'object', 'properties': {'op': {'type': 'string', 'enum': ['add']}, 'item_id': {'type': 'string'}}, 'required': ['op', 'item_id']}
    rem2 = {'type': 'object', 'properties': {'op': {'type': 'string', 'enum': ['remove']}, 'item_id': {'type': 'string'}}, 'required': ['op', 'item_id']}
    faults = []
    got = S({'op': 'remove', 'item_id': 'p-1'}, R({'oneOf': [add2, rem2]}), 'args', faults)
    out.append(('C7 a union told apart by an enum field: no false fault', got == {'op': 'remove', 'item_id': 'p-1'} and not faults, f'{json.dumps(got)} {faults}'))
    faults = []
    got = S({'op': 'delete', 'item_id': 'p-1'}, R({'oneOf': [add, rem]}), 'args', faults)
    out.append(('C7 control: a value no branch allows is a fault, not a rewrite', got.get('op') == 'delete' and bool(faults), f'{json.dumps(got)} {faults}'))
    s1 = {'type': 'object', 'properties': {'item_id': {'type': 'string'}, 'action': {'description': 'what to do', 'allOf': [{'$ref': '#/definitions/Action'}]}, 'quantity': {'type': 'integer'}},
          'required': ['item_id', 'action'], 'definitions': {'Action': {'title': 'Action', 'enum': ['add', 'remove'], 'type': 'string'}}}
    r1 = R(s1)
    out.append(('C8 an enum under allOf and $ref is kept', r1['properties']['action'].get('enum') == ['add', 'remove'], json.dumps(r1['properties']['action'])))
    faults = []
    got = S({'item_id': 'p-1', 'action': 'ADD'}, r1, 'args', faults)
    out.append(('C8 "ADD" is read as the allowed "add"', got.get('action') == 'add' and not faults, f'{got} {faults}'))
    faults = []
    S({'item_id': 'p-1', 'action': 'delete'}, r1, 'args', faults)
    out.append(('C8 "delete" is flagged', bool(faults), f'{faults}'))
    return out


def f4(m, client):
    out = []
    ep, _ = episode(m, client, [L('p-x', 'Mugs', 900, {'color': 'red'})], [('mug', 'Mugs', 1, [])], steps=30)
    quiet = [
        ('weight in pounds', 'I need a 20 pounds bag of dry dog food, grain free. My budget is $45.',
         {'items': [{'name': 'dry dog food', 'quantity': 1, 'budget': None, 'musts': ['weight: 20 pounds', 'diet: grain free']}], 'budget': 45, 'budget_scope': 'total'}),
        ('a per-unit limit, read as the item budget for both units', 'I need two ceramic mugs, at most $10 each.',
         {'items': [{'name': 'ceramic mug', 'quantity': 2, 'budget': 20, 'musts': ['material: ceramic']}], 'budget': None, 'budget_scope': 'each'}),
        ('a per-unit limit, read as one total', 'I need two ceramic mugs, at most $10 each.',
         {'items': [{'name': 'ceramic mug', 'quantity': 2, 'budget': None, 'musts': ['material: ceramic']}], 'budget': 20, 'budget_scope': 'total'}),
        ('a reference price', 'I want a desk lamp with a warm white bulb. I saw one for $35 at another shop, but I can spend up to $50.',
         {'items': [{'name': 'desk lamp', 'quantity': 1, 'budget': None, 'musts': ['light color: warm white']}], 'budget': 50, 'budget_scope': 'total'}),
        ('a delivery sentence', 'I want a blue yoga mat. It has to arrive before the weekend.',
         {'items': [{'name': 'yoga mat', 'quantity': 1, 'budget': None, 'musts': ['color: blue']}], 'budget': None, 'budget_scope': None}),
        ('cents in a specification', 'A pack of 12 AA batteries; each battery has to cost under 50 cents, so the pack at most $6.',
         {'items': [{'name': 'AA batteries', 'quantity': 1, 'budget': None, 'musts': ['pack size: 12']}], 'budget': 6, 'budget_scope': 'total'}),
    ]
    for name, request, brief in quiet:
        ep.request = request
        found = ep.brief_conflicts({**brief, 'roles': {'buy': 'checkout'}})
        out.append((f'C10 no false conflict: {name}', not found, f'{found}'))
    ep.request = 'I need a rain jacket (up to $200) and a wool hat (up to $50), but altogether I cannot spend more than $180.'
    legit = {'items': [{'name': 'rain jacket', 'quantity': 1, 'budget': 200, 'musts': []}, {'name': 'wool hat', 'quantity': 1, 'budget': 50, 'musts': ['material: wool']}],
             'budget': 180, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}
    ep.no_credit = True
    kept = ep.checked_brief(dict(legit), 'P')
    out.append(('C9 a legitimate total of 180 below a 200 item limit is kept', kept.get('budget') == 180, f"budget {kept.get('budget')} {kept.get('budget_scope')}"))
    dropped = {**legit, 'budget': None, 'budget_scope': 'each'}
    out.append(('C9 a re-reading that drops the stated 180 total is not taken', ep.budget_fields(legit, dropped) is None, ''))
    ep.request = 'Get me sneakers for no more than $28, and a hoodie for at most $83.'
    misread = {'items': [{'name': 'sneakers', 'quantity': 1, 'budget': 2800, 'musts': ['colour: white']}, {'name': 'hoodie', 'quantity': 1, 'budget': 8300, 'musts': []}],
               'budget': 2800, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}
    found = ep.brief_conflicts(misread)
    out.append(('check 1 flags a total equal to one item limit and below another, quoting the request', bool(found) and 'The request says: "' in found[0], (found or [''])[0][:160]))
    again = {'items': [{'name': 'sneakers', 'quantity': 1, 'budget': 2800, 'musts': ['colour: black']}, {'name': 'hoodie', 'quantity': 1, 'budget': 8300, 'musts': []}],
             'budget': None, 'budget_scope': 'each', 'roles': {'buy': 'checkout'}}
    fixed = ep.budget_fields(misread, again)
    ok = bool(fixed) and fixed.get('budget') is None and fixed['items'][0]['musts'] == ['colour: white']
    out.append(('C10 a re-reading resolving check 1 is taken for its budget fields only (its other changes are not)', ok, f"{fixed and (fixed.get('budget'), fixed['items'][0]['musts'])}"))
    invented = {**again, 'items': [{**again['items'][0], 'budget': 2500}, again['items'][1]]}
    out.append(('C10 a re-reading with an amount the request never gives is not taken', ep.budget_fields(misread, invented) is None, ''))
    return out


D5_TRUE = [
    ('Anything about the length?', 'The length should be 12 inches.', 'length: 12 inch'),
    ('What capacity?', 'A capacity of two litres.', 'capacity: 2 liter'),
    ('Pack size?', 'A pack size of six, please.', 'pack size: 6'),
    ('Which size?', "Size 8 in women's.", 'size: 8'),
    ('What kind of material?', 'Material should be glass.', 'material: glass'),
    ('Power source?', 'The power source has to be batteries.', 'power source: battery'),
    ('How many people should the tent sleep?', 'It has to sleep two people.', 'capacity: 2 people'),
    ('Do you need it to be waterproof?', 'Yes, it must be.', 'waterproof: yes'),
    ('Would you like it in cotton?', 'Yes please, cotton is the only thing I wear.', 'material: cotton'),
    ('What material would you like?', 'Cotton only, please.', 'material: cotton'),
    ('How should it be packaged?', 'In boxes, please.', 'packaging: box'),
    ('Any colour you want to avoid?', 'Not red, please.', 'color: not red'),
    ('What size blade?', 'A 12-inch blade.', 'blade length: 12 inch'),
    ('How big a capacity?', '1.5L would be great.', 'capacity: 1.5 l'),
    ('Which colour?', 'The same colour as the kettle Ovarno sells.', 'color: same as the kettle Ovarno sells'),
    ('Anything else?', 'It should be dishwasher safe.', 'dishwasher safe'),
    ('What material would you like for the shirt?', 'Cotton only, please.', 'material: cotton'),
    ('What colour would you like for the shirt?', 'Navy, nothing else.', 'colour: navy'),
    ('What size would you like for the shirt?', 'It has to be a large.', 'size: large'),
    ('What pack type would you like for the cola?', 'Singles only, no multipacks.', 'pack type: single'),
    ('What material would you like for the shirt?', "I'm firm on material: cotton.", 'material: cotton'),
    ('What colour would you like for the shirt?', 'Anything but black.', 'colour: not black'),
    ('What pack size would you like for the coffee capsules?', 'I have thought it through on pack type, and only single will do.', 'pack type: single'),
    ('What screen size would you like for the TV?', 'Nothing under 43 inches.', 'screen size: at least 43 inch'),
    ('What screen size would you like for the TV?', 'At least 43 inches.', 'screen size: at least 43 inch'),
    ('What screen size would you like for the TV?', '43 inches or bigger.', 'screen size: at least 43 inch'),
    ('What screen size would you like for the TV?', 'It must be 43 inch or more.', 'screen size: at least 43 inch'),
    ('What capacity would you like for the backpack?', 'No less than 30 litres.', 'capacity: at least 30 l'),
    ('What capacity would you like for the backpack?', '30 L minimum.', 'capacity: at least 30 l'),
    ('What weight would you like for the dumbbell?', 'Under 2 kg, please.', 'weight: at most 2 kg'),
    ('What input voltage would you like for the router?', 'It has to read 5V.', 'input voltage: 5V'),
    ('What maximum download speed would you like for the router?', 'Nothing else will do except 100-499 mbps.', 'maximum download speed: 100-499 mbps'),
]
D5_INVENTED = [
    ('What delivery would you like for the router?', "I don't mind, just as long as it's quick.", 'speed: quick'),
    ('What season would you like for the fall/winter boots?', 'No preference on season.', 'season: fall/winter'),
    ('What length would you like for the cable?', 'The length should be 2 metres.', 'length: 3 m'),
]
D5_REPORTED = [
    ('Anything about the size?', 'The size should be extra large.', 'size: XL'),
    ('What size do you need?', 'Size L, please.', 'size: large'),
    ('Which colour?', 'Black.', 'color: black or navy'),
    ('What speed would you like for the router?', "I don't mind, just as long as it's quick.", 'speed: quick'),
    ('What colour would you like for the shirt?', 'Any colour is fine by me.', 'colour: any'),
]


def f5(m, client):
    out = []
    ep, _ = episode(m, client, [L('p-x', 'Mugs', 900, {'color': 'red'})], [('mug', 'Mugs', 1, [])], steps=30)
    for (q, a, need), true in [(c, True) for c in D5_TRUE] + [(c, False) for c in D5_INVENTED]:
        kept = bool(ep.grounded_needs([(1, q, a)], {'needs': [{'item': 1, 'need': need}]}).get('needs'))
        out.append((f"C11 {'true, kept' if true else 'invented, dropped'}: {a} -> {need}", kept == true, 'kept' if kept else 'dropped'))
    for q, a, need in D5_REPORTED:
        kept = bool(ep.grounded_needs([(1, q, a)], {'needs': [{'item': 1, 'need': need}]}).get('needs'))
        print('reported', f'{a} -> {need}:', 'kept' if kept else 'dropped')
    return out


def main():
    m, client = LIB['load'](sys.argv[1])
    good = total = 0
    for part in (f1, f2, f3, f4, f5):
        try:
            results = part(m, client)
        except Exception as exc:
            results = [(f'{part.__name__} could not run on this agent', False, repr(exc)[:120])]
        for name, ok, seen in results:
            good += bool(ok)
            total += 1
            print('ok ' if ok else 'BAD', name, '|', seen)
    print('passed', good, 'of', total)


if __name__ == '__main__':
    main()
