"""Exercise the deferred v10 cart findings with synthetic store observations."""

import argparse
import json
from pathlib import Path
import runpy


REPO = Path('/work/_tensor/oro/private/oro')
FIXTURE = runpy.run_path(str(REPO / 'forks/fork_2/checks/finish.py'), run_name='fixture')
SUPPORT = runpy.run_path(str(REPO / 'notes/review-fork2-v5-2026-12-11/scripts/code/common.py'))
HOODIE = 'p-synthetic01'
REQUIREMENT = ('hoodie', 'Hoodies', 1, ['color: black'])
PRODUCT = {'id': HOODIE, 'name': 'Everyday pullover hooded sweatshirt', 'brand': 'Example',
           'price': 100, 'stock_ok': True, 'aisle_name': 'Hoodies', 'about_text': '',
           'facts': {'color': 'black', 'material': 'cotton'}}


class ChangedLineStore:
    def __init__(self, limit):
        self.limit = limit
        self.quantity = 0
        self.calls = []
        self.ordered = None

    def respond(self, envelope):
        action = envelope['action']
        name, args = action['name'], action['args']
        event = {'tool': name}
        finished = False
        if name == 'put_quantity':
            assert args['article'] == HOODIE
            delta = args.get('count_needed', 1)
            if args['verb_type'] == 'plus':
                self.quantity = min(self.limit, self.quantity + delta)
            else:
                self.quantity = max(0, self.quantity - delta)
            observation = {'id': HOODIE, 'qty': self.quantity}
            event.update(delta=delta, verb=args['verb_type'], receipt_quantity=self.quantity)
        elif name == 'trolley_contents':
            line = {'id': HOODIE, 'name': PRODUCT['name'], 'price': PRODUCT['price'], 'qty': self.quantity}
            observation = {'grand_total_cost': PRODUCT['price'] * self.quantity,
                           'lines_lines': [line] if self.quantity else []}
            event['snapshot_quantity'] = self.quantity
        elif name == 'detail_product':
            observation = dict(PRODUCT)
        elif name == 'submit_purchase':
            self.ordered = self.quantity
            finished = bool(self.ordered)
            observation = {'fine': True} if finished else {'issue': 'nothing selected'}
        elif name == 'decline':
            finished, observation = True, {'fine': True}
        else:
            raise AssertionError(name)
        self.calls.append(event)
        return {'observation': observation, 'finished': finished, 'step': len(self.calls), 'replayed': False}


def changed_line(agent, client, path, limit):
    def schema(name, description, properties=None, required=()):
        return {'type': 'function', 'function': {'name': name, 'description': description,
                'parameters': {'type': 'object', 'properties': properties or {}, 'required': list(required)}}}

    store = ChangedLineStore(limit)
    client.handler = store.respond
    tools = [schema('put_quantity', 'Adjust bag: add or remove units on line; replies with changed line.',
                    {'article': {'type': 'string'}, 'count_needed': {'type': 'integer', 'minimum': 1},
                     'verb_type': {'type': 'string', 'enum': ['plus', 'discard']}}, ('article', 'verb_type')),
             schema('submit_purchase', 'Turn bag into order; chat closes after this call.'),
             schema('decline', 'Wrap up with no order; chat closes.', {'explanation_note': {'type': 'string'}}),
             schema('detail_product', 'Full detail on single article.', {'chosen_item_id': {'type': 'string'}},
                    ('chosen_item_id',))]
    has_view = path != 'ordinary_without_view'
    if has_view:
        tools.append(schema('trolley_contents', 'Your bag.'))
    roles = {'search': None, 'open': 'detail_product', 'offer': None, 'compare': None,
             'cart': 'put_quantity', 'cart_view': 'trolley_contents' if has_view else None,
             'buy': 'submit_purchase', 'refuse': 'decline', 'ask': None}
    steps = 2 if path in ('ordinary_last_step', 'recovery_from_decline') else 18
    ep = agent.Loom({'environment': {'binding': {}, 'policy_view': {
        'query': 'Buy exactly two black hoodies.', 'tools': tools, 'max_steps': steps}}})
    ep.no_credit = True
    ep.roles = roles
    ep.brief = {'roles': dict(roles), 'buy_args': {}, 'refuse_args': {}, 'pick': 'any', 'process': []}
    ep.items = [agent.Item('hoodie', 'Hoodies', 2, ['color: black'])]
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'listings_set': [{k: v for k, v in PRODUCT.items() if k != 'facts'}]})
    ep.absorb(PRODUCT)
    after_receipt = after_view = None
    call = SUPPORT['call']
    if path == 'recovery_from_decline':
        call(ep, 'decline', {})
    elif path == 'recovery':
        ep.order_proven('offline-recovery')
    else:
        call(ep, 'put_quantity', {'article': HOODIE, 'count_needed': 2, 'verb_type': 'plus'}, 'add')
        after_receipt = ep.held_units(HOODIE)
        if path == 'ordinary_explicit_view':
            call(ep, 'trolley_contents', {}, 'view')
            after_view = ep.held_units(HOODIE)
        call(ep, 'submit_purchase', {}, 'buy')
    assert store.calls[0] == {'tool': 'put_quantity', 'delta': 2, 'verb': 'plus', 'receipt_quantity': limit}
    return {'finding': 'changed_line', 'path': path, 'max_steps': steps, 'view_declared': has_view,
            'held_after_receipt': after_receipt, 'held_after_explicit_view': after_view,
            'held_at_end': ep.held_units(HOODIE), 'ordered_quantity': store.ordered, 'calls': store.calls}


class QuoteStockStore(FIXTURE['Store']):
    def __init__(self, listing, quantity, fee):
        super().__init__({HOODIE: listing})
        self.cart = {HOODIE: quantity}
        self.fee = fee
        self.charged = None
        self.rejections = 0

    def cart_state(self):
        cart = super().cart_state()
        if self.fee is not None:
            return {**cart, 'line_subtotal': cart['total'], 'delivery_fee': self.fee,
                    'total': cart['total'] + self.fee, 'currency': 'USD'}
        return cart

    def respond(self, envelope):
        if envelope['action']['name'] == 'checkout':
            available = self.listings[HOODIE]['in_stock']
            if type(available) is int and available < self.cart.get(HOODIE, 0):
                self.step += 1
                self.calls.append('checkout')
                self.rejections += 1
                return {'observation': {'error': {'code': 'stockout', 'available_units': available},
                                        'recoverable': True}, 'finished': False, 'step': self.step}
            self.charged = self.cart_state()['total']
        return super().respond(envelope)


def quote_or_stock(agent, client, path, *, fee=None, available=True):
    counts = type(available) is int
    quantity, price = (2, 20) if counts else (1, 90)
    listing = FIXTURE['listing'](HOODIE, 'Hoodies', price, PRODUCT['facts'], available)
    listing['currency'] = 'USD'
    item = ('hoodie', 'Hoodies', quantity, ['color: black'])
    ep, _ = FIXTURE['episode'](agent, client, [listing], [item], budget=100, steps=18, cart=[(HOODIE, quantity)])
    ep.brief['budget_unit'] = 'USD'
    store = QuoteStockStore(listing, quantity, fee)
    client.handler = store.respond
    if fee is not None:
        ep.schemas['cart_show']['description'] = 'Return the current cart and final USD total, including mandatory delivery.'
    if counts:
        ep.schemas['open_item']['description'] = 'Numeric in_stock is the exact current saleable quantity of this SKU for the cart.'
        SUPPORT['call'](ep, 'open_item', {'item_id': HOODIE}, 'stock')
    SUPPORT['call'](ep, 'cart_show', {}, 'view')
    evidence = {'finding': 'numeric_stock' if counts else 'payable_total', 'path': path,
                'fee': fee, 'available_seen': ep.rows[HOODIE][ep.stock_key], 'required_quantity': quantity,
                'quote_seen': ep.cart_view['total'], 'controller_total': ep.cart_total(),
                'buyable': ep.buyable(HOODIE), 'faults_before_checkout': len(ep.basket_faults() if hasattr(ep, 'basket_faults') else ep.line_faults())}
    if path == 'ordinary':
        SUPPORT['call'](ep, 'checkout', {}, 'buy')
    else:
        ep.finish()
    return {**evidence, 'checkout_calls': store.calls.count('checkout'), 'stock_rejections': store.rejections,
            'charged': store.charged, 'purchased': bool(SUPPORT['bought'](store))}


def ownership(agent, client, extra_kind):
    listing = SUPPORT['L']
    records = [listing('p-h00001', 'Hoodies', 3500, {'color': 'black'}),
               listing('p-x00002', 'Scarves', 1500, {'color': 'blue'})]
    extra_id = 'p-r00003'
    if extra_kind != 'absent':
        extra = listing(extra_id, 'Rakes', 500, {'finish': 'polished'})
        extra['title'] = 'Display listing from the common catalog'
        if extra_kind == 'unknown':
            extra.pop('category')
        records.append(extra)
    cart = [(r['item_id'], 1) for r in records]
    items = [REQUIREMENT, ('scarf', 'Scarves', 1, ['color: blue'])]
    ep, store = SUPPORT['episode'](agent, client, records, items, budget=7000, cart=cart, steps=20)
    owners, faults = ep.line_items(), (ep.basket_faults() if hasattr(ep, 'basket_faults') else ep.line_faults())
    ep.finish()
    bought = SUPPORT['bought'](store) or {}
    return {'finding': 'ownership', 'extra_kind': extra_kind, 'category_key': ep.category_key(),
            'assigned_lines': len(owners), 'faults_before_checkout': len(faults), 'bought_lines': len(bought),
            'extra_bought': extra_id in bought, 'zero_set_calls': sum(
                name == 'cart_set' and args.get('quantity') == 0 for name, args in store.log)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path, help='Path to a frozen agent module')
    agent, client = FIXTURE['load'](str(parser.parse_args().agent.resolve()))
    for path in ('ordinary_without_view', 'ordinary_last_step', 'ordinary_explicit_view',
                 'recovery', 'recovery_from_decline'):
        for limit in (2, 1):
            print(json.dumps(changed_line(agent, client, path, limit), sort_keys=True))
    for path in ('ordinary', 'finish'):
        for fee in (15, 5, None):
            print(json.dumps(quote_or_stock(agent, client, path, fee=fee), sort_keys=True))
        for available in (1, 2, 0):
            print(json.dumps(quote_or_stock(agent, client, path, available=available), sort_keys=True))
    for extra_kind in ('absent', 'unknown', 'known_other'):
        print(json.dumps(ownership(agent, client, extra_kind), sort_keys=True))


if __name__ == '__main__':
    main()
