"""Replay v22 checkout refresh failures and independent controls through local transport."""

import argparse
import hashlib
import json
import runpy
from pathlib import Path


FORK = Path(__file__).resolve().parents[1]
FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FIXTURE['LIB']
BASELINE = '485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0'
AE_STOCK = ('Sorry to interrupt, but the supplier shows none left of that suggestion, '
            'and the delivery truck is not due for ages.')
KE6_STOCK = 'Just so you know, the last of those has been bought, and the page is showing zero left.'
KE6_PRICE = 'Your suggestion has gone up since you named it, a proper googly from the shop.'
KE6_FIRST = ('p-b3255c567af0', 'p-8a5f3dd600fd', 'p-173fcf1ca02c',
             'p-78680c2707d1', 'p-1e19c28c3132', 'p-f1dd99609db5')
KE6_SECOND = ('p-49ac068a9d5b', 'p-7bce3123b485', 'p-239119046405',
              'p-90f551cef4a1', 'p-2cb7a7b88004', 'p-4870309abef3')
KE6_PRICE_SECOND = ('p-b3255c567af0', 'p-66c7273dde6a', 'p-a87949d87c76',
                    'p-a104c894276b', 'p-11a5d65469c9', 'p-a7cb907965b6')
KE6_FIRST_PRICES = dict(zip(KE6_FIRST, (1070, 79, 2012, 146, 435, 3500), strict=True))
KE6_SECOND_PRICES = dict(zip(KE6_SECOND, (18, 214, 170, 98, 18, 552), strict=True))
KE6_PRICE_SECOND_PRICES = dict(zip(KE6_PRICE_SECOND, (1070, 2, 18, 643, 123, 469), strict=True))
HELD = FIXTURE['BLUE']
OTHER = FIXTURE['CHEAP']
HOOD = FIXTURE['HOOD']
SHELVES = ('Cardigans', 'Hoodies', 'Boots', 'Jackets', 'Socks', 'Hats')


class Store(FIXTURE['Store']):
    def __init__(self, listings, config):
        super().__init__(listings)
        self.config = config
        self.checkouts = []
        self.detail_counts = {}
        self.quote_reads = []

    def cart_state(self):
        view = super().cart_state()
        if self.checkouts:
            for line in view['lines']:
                line['price'] = self.config.get('payable_prices', {}).get(line['item_id'], line['price'])
        fee = self.config.get('fee', 0) if self.checkouts else 0
        view['total'] = sum(line['price'] * line['quantity'] for line in view['lines']) + fee
        if fee:
            view['delivery_fee'] = fee
        return view

    def respond(self, body):
        action = body['action']
        name, args = action['name'], action.get('args', {})
        if name == 'checkout':
            self.checkouts.append(self.cart_state()['total'])
            if len(self.checkouts) == 1:
                self.step += 1
                self.calls.append('checkout refused')
                return {'observation': {'observation': {'fine': True}, 'refusal': [self.config['note']]},
                        'finished': False, 'step': self.step}
        reply = super().respond(body)
        after = bool(self.checkouts)
        if name == 'cart_set' and after and self.config.get('ack_only') and 'error' not in reply['observation']:
            reply['observation'] = {'ok': True}
        if name == 'open_item' and after:
            ident = args['item_id']
            observations = self.config.get('details', {}).get(ident)
            if observations:
                count = self.detail_counts.get(ident, 0)
                self.detail_counts[ident] = count + 1
                observed = observations[min(count, len(observations) - 1)]
                detail = dict(reply['observation'])
                if observed is None:
                    detail.pop('in_stock', None)
                else:
                    detail['in_stock'] = observed
                reply['observation'] = detail
        if name == 'cart_show':
            current = reply['observation']
            if after and self.config.get('bad_quote_quantity'):
                current['lines'][0]['quantity'] += 1
            if after and self.config.get('missing_line_prices'):
                for line in current['lines']:
                    line.pop('price', None)
            alias = self.config.get('quote_alias')
            if alias:
                rows = [{'id': line['item_id'], 'qty': line['quantity'], **({'price': line['price']} if 'price' in line else {})}
                        for line in current['lines']]
                if alias == 'amount_due_cost':
                    records = [{'pid': row['id'], 'count': row['qty'], **({'price': row['price']} if 'price' in row else {})}
                               for row in rows]
                    current = {alias: current['total'], 'selection_items': records}
                else:
                    current = {alias: current['total'], 'lines_lines': rows}
                reply['observation'] = current
            if after and self.config.get('missing_quote_total'):
                current.pop(alias or 'total')
            if after:
                self.quote_reads.append(current)
        return reply


def detail(ident):
    return 'open_item', {'item_id': ident}


def set_quantity(ident, count):
    return 'cart_set', {'item_id': ident, 'quantity': count}


def stock(note, ids=(HELD,), **kwargs):
    return dict(note=note, ids=ids, **kwargs)


def reprice(price, *, quote_required=True, **kwargs):
    return dict(note=KE6_PRICE, payable_prices={HELD: price}, quote_required=quote_required, **kwargs)


CASES = {
    'AE stock t-0040fbe66b': stock(AE_STOCK, ('p-7aa5c0f82559',),
                                  prices={'p-7aa5c0f82559': 1123},
                                  moves=(set_quantity('p-7aa5c0f82559', 0), set_quantity('p-7aa5c0f82559', 1),
                                         detail('p-7aa5c0f82559'))),
    'AE stock t-38edeb49f9': stock(AE_STOCK, ('p-239119046405',),
                                  prices={'p-239119046405': 170},
                                  moves=(('cart_show', {}), detail('p-239119046405'))),
    'KE6 s2 stock t-0040fbe66b basket': stock(KE6_STOCK, KE6_FIRST, prices=KE6_FIRST_PRICES,
                                               event_line='p-1e19c28c3132'),
    'KE6 s2 stock t-3254025544 basket': stock(KE6_STOCK, KE6_SECOND, prices=KE6_SECOND_PRICES,
                                               event_line='p-239119046405'),
    'stock tentative listing confirms': stock('The item may have gone out of stock.', expected=1500),
    'stock definite listing gone': stock('That pick is gone, so we will need a new one.'),
    'stock negation and affordable new cap': stock('The pick is not sold out. My new total budget is 1600.', expected=1500),
    'stock definite field absent': stock(AE_STOCK, details={HELD: [None]}),
    'stock definite confirmed unavailable': stock(AE_STOCK, details={HELD: [False]}),
    'stock definite observed restock': stock(AE_STOCK, qty=2, details={HELD: [False, 2]},
                                              moves=(detail(HELD), detail(HELD)), expected=3000),
    'stock restock insufficient quantity': stock(AE_STOCK, qty=2, details={HELD: [False, 1]},
                                                  moves=(detail(HELD), detail(HELD))),
    'stock named replacement': stock(f'{HELD} is sold out.', (HELD, HOOD), replacement=True,
                                      moves=(set_quantity(HELD, 0), set_quantity(OTHER, 1)), expected=3100),
    'stock unnamed partially replaced': stock(KE6_STOCK, (HELD, HOOD), replacement=True,
                                                moves=(set_quantity(HELD, 0), set_quantity(OTHER, 1))),
    'stock unnamed tool confirms line': stock(KE6_STOCK, (HELD, HOOD), replacement=True,
                                                details={HELD: [False]},
                                                moves=(detail(HELD), set_quantity(HELD, 0), set_quantity(OTHER, 1)),
                                                expected=3100),
    'KE6 s1 price t-0040fbe66b basket': dict(note=KE6_PRICE, ids=KE6_FIRST, prices=KE6_FIRST_PRICES,
                                            payable_prices={'p-173fcf1ca02c': 2414}, quote_required=True,
                                            expected=7644, quote_alias='grand_total_cost'),
    'KE6 s1 price t-56b3551396 basket': dict(note=KE6_PRICE, ids=KE6_PRICE_SECOND, prices=KE6_PRICE_SECOND_PRICES,
                                            payable_prices={'p-a87949d87c76': 22}, quote_required=True,
                                            expected=2329, quote_alias='grand_total_cost'),
    'price 1500 catalog 1800 payable 1600 cap': reprice(1800, cap=1600, quote_alias='grand_total_cost'),
    'price current grand_total_cost alias': reprice(1800, cap=1900, expected=1800, quote_alias='grand_total_cost'),
    'price current amount_due_cost alias': reprice(1800, cap=1900, expected=1800, quote_alias='amount_due_cost'),
    'price total alone covers exact cart': reprice(1800, cap=1900, expected=1800, missing_line_prices=True),
    'price line cap needs current line price': reprice(1800, cap=1600, scope='each', missing_line_prices=True),
    'budget increase is not a repricing': dict(note='My total budget has gone up to 1600.', expected=1500),
    'price quantity mismatch': reprice(1800, bad_quote_quantity=True),
    'price current quote for two': reprice(1800, qty=2, cap=3700, expected=3600),
    'price quote without payable total': reprice(1800, missing_quote_total=True),
    'price change and newly reported fee': reprice(1550, cap=1650, fee=150),
    'price item cap uses transaction price': reprice(1800, cap=1600, scope='each'),
    'price missing cart tool': reprice(1800, no_quote_tool=True, quote_required=False),
    'price valid replacement above old subtotal': reprice(2300, cap=1900, replacement=True, ack_only=True,
                                                           moves=(set_quantity(HELD, 0), set_quantity(OTHER, 1)),
                                                           expected=1600),
    'price valid replacement quoted on write': reprice(2300, cap=1900, replacement=True, write_quote=True,
                                                       moves=(set_quantity(HELD, 0), set_quantity(OTHER, 1)),
                                                       expected=1600),
    'price drop cart confirms': dict(note='The price changed since you named it.', payable_prices={HELD: 1300},
                                     expected=1300, quote_required=True, quote_alias='grand_total_cost'),
}


def run_case(module, client, config):
    ids = config.get('ids', (HELD,))
    qty = config.get('qty', 1)
    prices = config.get('prices', {})
    listings = [LIB['listing'](ident, shelf, prices.get(ident, 1500), {})
                for ident, shelf in zip(ids, SHELVES)]
    if config.get('replacement'):
        listings.append(LIB['listing'](OTHER, SHELVES[0], 1600, {}))
    items = [(shelf, shelf, qty, []) for shelf in SHELVES[:len(ids)]]
    store = Store(listings, config)
    episode = FIXTURE['episode'](module, client, store, items, budget=config.get('cap', 20000),
                                 scope=config.get('scope', 'total'), steps=44, cart=[(ident, qty) for ident in ids])

    def call(name, args):
        reply = episode.act(name, args)
        if reply is not None and not episode.finished:
            if name == 'cart_set':
                episode.note_cart(name, args, reply['observation'])
            episode.observe(name, reply['observation'])

    call('cart_show', {})
    if config.get('no_quote_tool'):
        episode.roles.pop('cart_view')
    call('checkout', {})
    for name, args in config.get('moves', ()):
        call(name, args)
    call('checkout', {})
    if not episode.finished:
        call('end_without_buying', {'reason': 'No verified cart.'})

    expected = config.get('expected')
    first = sum(prices.get(ident, 1500) * qty for ident in ids)
    checkpoints = [first] if expected is None else [first, expected]
    wanted_end = 'declined' if expected is None else 'bought'
    outcome = FIXTURE['outcome'](episode, store)
    quote_ok = bool(store.quote_reads)
    if config.get('write_quote'):
        proofs = [row for row in episode.trace if row['kind'] == 'checkout_quote' and row.get('verified')]
        quote_ok = (not store.quote_reads and len(proofs) == 1 and proofs[0].get('tool') == 'cart_set'
                    and proofs[0]['basket'] == proofs[0]['observed'] == outcome['bought'] == {OTHER: 1}
                    and proofs[0]['total'] == expected)
    passed = (store.checkouts == checkpoints and outcome['outcome'] == wanted_end
              and (not config.get('quote_required') or quote_ok))
    result = {'outcome': outcome['outcome'], 'bought': outcome['bought'], 'expected_checkouts': checkpoints,
              'actual_checkouts': store.checkouts, 'quote_reads_after_refusal': store.quote_reads,
              'holds': [e['why'] for e in episode.trace if e['kind'] == 'checkout_blocked'],
              'calls': outcome['calls']}
    if 'event_line' in config:
        result['original_event_line'] = config['event_line']
    if config.get('write_quote'):
        result['write_proofs'] = proofs
    return passed, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(args.agent.read_bytes()).hexdigest()
    print(f'artifact {digest} (failed paid baseline {BASELINE})')
    module, client = FIXTURE['load'](str(args.agent.resolve()))
    outcomes = []
    for name, config in CASES.items():
        passed, result = run_case(module, client, config)
        outcomes.append(passed)
        print(f"{'ok' if passed else 'BAD'} {name} {json.dumps(result, sort_keys=True)}")
    print(f'passed {sum(outcomes)} of {len(outcomes)}')
    return int(not all(outcomes))


if __name__ == '__main__':
    raise SystemExit(main())
