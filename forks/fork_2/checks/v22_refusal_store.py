"""Checkout refresh controls using a scripted, fork-local store."""

import argparse
import json
import runpy
from pathlib import Path


FORK = Path(__file__).resolve().parents[1]
FS = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FS['LIB']
HELD = FS['BLUE']
OTHER = FS['CHEAP']


class Store(FS['Store']):
    def __init__(self, *, note, new_price=None, new_stock=None, alternative=None, refresh='full'):
        rows = list(LIB['CARDS'])
        if alternative is not None:
            rows.append(LIB['listing'](OTHER, 'Cardigans', alternative, {'color': 'blue', 'material': 'wool'}))
        super().__init__(rows)
        self.note = note
        self.new_price = new_price
        self.new_stock = new_stock
        self.refresh = refresh
        self.refusal = False
        self.queries = []

    def respond(self, body):
        action = body['action']
        name, args = action['name'], action.get('args') or {}
        if name == 'checkout' and not self.refusal:
            self.refusal = True
            self.step += 1
            self.calls.append(f"checkout {self.cart_state()['total']} refused")
            if self.new_price is not None:
                self.listings[HELD]['price'] = self.new_price
            if self.new_stock is not None:
                self.listings[HELD]['in_stock'] = self.new_stock
            return {'observation': {'observation': {'status': 'ordered'}, 'refusal': [self.note]},
                    'finished': False, 'step': self.step}
        result = super().respond(body)
        if self.refusal and name in ('open_item', 'cart_show'):
            self.queries.append((name, args.get('item_id')))
            if name == 'cart_show' and self.refresh == 'cart_alias':
                cart = result['observation']
                result['observation'] = {'grand_total_cost': cart['total'],
                                         'lines_lines': [{'id': line['item_id'], 'qty': line['quantity'],
                                                          'price': line['price']} for line in cart['lines']]}
            if name == 'open_item' and args.get('item_id') == HELD:
                if self.refresh == 'partial':
                    result['observation'] = {'item_id': HELD, 'title': 'Listing detail unavailable'}
                elif self.refresh == 'fails':
                    result['observation'] = {'error': 'Listing detail unavailable'}
        return result


CASES = {
    'R1': (dict(note='The price changed since you named it.', new_price=1300), {'bought': {HELD: 1}, 'read': True}),
    'R2': (dict(note='The price changed since you named it.', new_price=2300, alternative=1700),
           {'bought': {OTHER: 1}, 'read': True}),
    'R3': (dict(note='The price changed since you named it.', refresh='missing'), {'bought': {}, 'read': False}),
    'R4': (dict(note='The price changed since you named it.', refresh='partial'), {'bought': {}, 'read': True}),
    'R5': (dict(note='The item may have gone out of stock.'), {'bought': {HELD: 1}, 'read': True}),
    'R6': (dict(note='That listing is out of stock. My new total budget is 1200.', new_stock=False, alternative=1000),
           {'bought': {OTHER: 1}, 'read': True}),
    'R7': (dict(note='My new total budget is 1200. That listing is out of stock.', new_stock=False, alternative=1000),
           {'bought': {OTHER: 1}, 'read': True}),
    'R8': (dict(note='The price changed since you named it.', refresh='fails'), {'bought': {}, 'read': True}),
    'R9': (dict(note='The price changed since you named it.', refresh='missing', alternative=1700),
           {'bought': {OTHER: 1}, 'read': False}),
    'R10': (dict(note='The price changed since you named it.', refresh='cart_alias', new_price=1300),
            {'bought': {HELD: 1}, 'read': True}),
}


def check(agent, store_args, expected):
    module, client = FS['load'](str(agent))
    store = Store(**store_args)
    ep = FS['episode'](module, client, store, [('cardigan', 'Cardigans', 1, ['color: blue'])],
                       budget=2000, steps=36, cart=[(HELD, 1)])
    if store.refresh not in ('full', 'cart_alias'):
        ep.roles.pop('cart_view', None)
    if store.refresh in ('missing', 'cart_alias'):
        ep.roles.pop('open', None)
        ep.roles.pop('offer', None)
    request = 'Buy one blue cardigan for at most 2000 in total.'
    FS['force_end'](ep, module, request)
    result = FS['outcome'](ep, store)
    result['refresh'] = store.queries
    result['refresh_trace'] = [event for event in ep.trace if event['kind'].startswith('checkout_')]
    bought = expected['bought']
    ended = 'bought' if bought else 'declined'
    checkouts = [call for call in store.calls if call.startswith('checkout')]
    read = ('open_item', HELD) in store.queries or ('cart_show', None) in store.queries
    alternative = store_args.get('alternative')
    paid = alternative if alternative is not None else store_args.get('new_price', 1500)
    expected_checks = [f'checkout 1500 refused'] + ([f'checkout {paid}'] if bought else [])
    return (result['outcome'] == ended and result['bought'] == bought and read == expected['read']
            and checkouts == expected_checks), result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    passed = 0
    for name, (store_args, expected) in CASES.items():
        try:
            ok, result = check(args.agent.resolve(), store_args, expected)
        except Exception as exc:
            ok, result = False, {'exception': type(exc).__name__, 'detail': str(exc)}
        passed += bool(ok)
        print(f'{"ok" if ok else "BAD"} {name} {json.dumps(result, sort_keys=True)}', flush=True)
    print(f'passed {passed} of {len(CASES)}')
    return int(passed != len(CASES))


if __name__ == '__main__':
    raise SystemExit(main())
