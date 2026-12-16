"""Exercise the two KE6 cart mutation contracts through local tool dispatch."""

import argparse
import hashlib
import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace


FORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FORK.parents[1] / 'tests'))
import r20_replica_world as REPLICA

FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LISTING = FIXTURE['LIB']['listing']
HELD, OTHER, HOOD = FIXTURE['BLUE'], FIXTURE['CHEAP'], FIXTURE['HOOD']
REPRICE = 'Your suggestion has gone up since you named it, a proper googly from the shop.'


class MutationStore(FIXTURE['Store']):
    def __init__(self, style, note, fee=0):
        super().__init__([LISTING(HELD, 'Cardigans', 100, {'color': 'blue'}),
                          LISTING(OTHER, 'Cardigans', 115, {'color': 'blue'}),
                          LISTING(HOOD, 'Hoodies', 70, {'color': 'black'})])
        self.style = style
        self.contract = REPLICA.RACE48_STYLES[style]
        self.fields, self.line_keys, self.total_key = self.contract['cart_keys']
        self.cart_tool, self.cart_args = self.contract['put_quantity']
        self.read_tool, self.read_args = self.contract['detail_product']
        self.note = note
        self.fee = fee
        self.after_refusal = False
        self.quote_mode = 'good'
        self.decision_totals = []
        self.catalog_reads = []

    def listing(self, ident):
        row = self.listings[ident]
        record = {'id': ident, 'name': row['title'], 'aisle_name': row['category'], 'price': row['price'],
                  'stock_ok': row['in_stock'], 'facts': row['attributes'], 'brand': 'Store'}
        return REPLICA.present_record(record, self.style, detail=True, as_text=False)

    def cart_state(self):
        cart = super().cart_state()
        if self.after_refusal:
            for line in cart['lines']:
                if line['item_id'] == HELD:
                    line['price'] = 150
            cart['total'] = sum(line['price'] * line['quantity'] for line in cart['lines']) + self.fee
        return cart

    def current_quote(self):
        cart = self.cart_state()
        trolley = [{'id': line['item_id'], 'name': self.listings[line['item_id']]['title'],
                    'price': line['price'], 'qty': line['quantity']} for line in cart['lines']]
        replica = SimpleNamespace(variants=(), contract_style=self.style, trolley=trolley)
        result = REPLICA.ReplicaWorld.present(replica, 'put_quantity', {})
        if self.after_refusal and self.fee:
            result['delivery_fee'] = self.fee
        rows = result[self.fields]
        if self.quote_mode == 'quantity mismatch':
            rows[0][self.line_keys['qty']] += 1
        if self.quote_mode == 'conflicting quantities':
            rows[0]['qty'] = rows[0][self.line_keys['qty']]
            rows[0][self.line_keys['qty']] += 1
        if self.quote_mode == 'missing line':
            rows.pop()
        if self.quote_mode == 'duplicate line':
            rows.append(rows[0].copy())
        if self.quote_mode == 'missing price':
            next(row for row in rows if row[self.line_keys['id']] == HELD).pop(self.line_keys['price'])
        if self.quote_mode == 'missing total':
            result.pop(self.total_key)
        if self.quote_mode == 'conflicting totals':
            result.update(payable_total=cart['total'], amount_due=cart['total'] - 35)
        if self.quote_mode == 'complete payable':
            result.pop(self.total_key)
            result['payable_total'] = cart['total']
        if self.quote_mode == 'invalid unit':
            result[self.total_key] = {'amount': cart['total'], 'currency': 'EUR'}
        wrapper = 'rito' if self.style == 'A' else 'pefe'
        if self.quote_mode == 'declared amount due':
            lines = [{'id': row[self.line_keys['id']], 'qty': row[self.line_keys['qty']],
                      'unit_price': row[self.line_keys['price']]} for row in rows]
            return {wrapper: {'snapshot': {'cart_lines': lines, 'amount_due': cart['total']}}}
        if self.quote_mode == 'refused cart payload':
            result['refused'] = True
        return {wrapper: result}

    def terminal(self, commit):
        self.step += 1
        if commit:
            total = self.cart_state()['total']
            self.decision_totals.append(total)
            if not self.after_refusal and self.note:
                self.after_refusal = True
                return {'observation': {'observation': self.contract['finish_ok'], 'refusal': [self.note]},
                        'finished': False, 'step': self.step}
        self.ended = ('bought', dict(self.cart)) if commit else ('declined', {})
        return {'observation': self.contract['finish_ok'], 'finished': True, 'step': self.step}

    def respond(self, envelope):
        action = envelope['action']
        name, args = action['name'], action['args']
        if name == self.cart_tool:
            self.step += 1
            item, count = args[self.cart_args['article']], args[self.cart_args['count_needed']]
            if self.quote_mode == 'refused write':
                return {'observation': {'error': 'quantity unavailable'}, 'finished': False, 'step': self.step}
            if self.quote_mode == 'cart in nested error':
                seen = {'envelope': {'error': self.current_quote()}}
                return {'observation': seen, 'finished': False, 'step': self.step}
            if self.quote_mode == 'refused cart payload':
                return {'observation': self.current_quote(), 'finished': False, 'step': self.step}
            self.cart[item] = count
            return {'observation': self.current_quote(), 'finished': False, 'step': self.step}
        if name == self.read_tool:
            self.step += 1
            # The offer always reports the earlier catalog amount, even after checkout reprices the cart.
            item = args[self.read_args['chosen_item_id']]
            self.catalog_reads.append((item, self.listings[item]['price']))
            return {'observation': self.listing(item), 'finished': False, 'step': self.step}
        if self.style == 'B' and name == self.contract['finish'][0]:
            return self.terminal(args['KindType'] == 'commit')
        if self.style == 'A' and name in (self.contract['submit_purchase'][0], self.contract['decline'][0]):
            return self.terminal(name == self.contract['submit_purchase'][0])
        raise AssertionError(f'unexpected store tool {name}')


def episode(module, client, store, budget, scope, qty, advertises_total):
    FIXTURE['install'](client, store)
    tools = REPLICA.renamed_tools(store.style, REPLICA.observed_tools())
    if not advertises_total:
        cart_tool = next(tool['function'] for tool in tools if tool['function']['name'] == store.cart_tool)
        cart_tool['description'] = 'Set the quantity of one listing. Returns the current cart lines.'
    query = 'Buy a blue cardigan and a black hoodie within my spending limit.'
    ep = module.Loom({'environment': {'policy_view': {'query': query, 'tools': tools, 'max_steps': 40},
                                      'binding': {}}})
    ep.no_credit = True
    ep.request = query
    ep.roles = {'cart': store.cart_tool, 'open': store.read_tool}
    if store.style == 'A':
        ep.roles.update(buy=store.contract['submit_purchase'][0], refuse=store.contract['decline'][0])
        buy_args, refuse_args = {}, {}
    else:
        ep.roles.update(buy=store.contract['finish'][0], refuse=store.contract['finish'][0])
        buy_args, refuse_args = {'KindType': 'commit'}, {'KindType': 'no_order'}
    ep.brief = {'buy_args': buy_args, 'refuse_args': refuse_args, 'budget_scope': scope,
                'budget_unit': 'US cents', 'pick': 'any', 'process': []}
    ep.budget = budget
    ep.items = [module.Item('cardigan', 'Cardigans', qty, []), module.Item('hoodie', 'Hoodies', 1, [])]
    ep.price_key, ep.stock_key = store.line_keys['price'], 'in_stock'
    for ident in store.listings:
        ep.absorb(store.listing(ident))
    return ep


def set_quantity(ep, store, ident, count, mode='good'):
    store.quote_mode = mode
    args = {store.cart_args['article']: ident, store.cart_args['count_needed']: count}
    call = {'id': f'cart-{ep.step}', 'function': {'name': store.cart_tool, 'arguments': args}}
    return ep.call_reply([call], 0, call, {})


def run_case(module, client, style, moves, expected, *, cap=300, scope='total', qty=1, fee=0,
             note=REPRICE, quote=None, catalog_after_quote=False, advertises_total=True):
    store = MutationStore(style, note, fee)
    ep = episode(module, client, store, cap, scope, qty, advertises_total)
    set_quantity(ep, store, HELD, qty)
    set_quantity(ep, store, HOOD, 1)
    first = ep.act(ep.roles['buy'], ep.brief['buy_args'])
    assert first and bool(note) != ep.finished, (first, ep.checkout_blocked)
    if note:
        for move in moves:
            set_quantity(ep, store, *move)
        if catalog_after_quote:
            result = ep.act(store.read_tool, {store.read_args['chosen_item_id']: HELD})
            ep.absorb(result['observation'])
            assert store.catalog_reads == [(HELD, 100)]
        ep.act(ep.roles['buy'], ep.brief['buy_args'])
        if not ep.finished:
            ep.act(ep.roles['refuse'], ep.brief['refuse_args'])
    proofs = [row for row in ep.trace if row['kind'] == 'checkout_quote' and row.get('verified') is True]
    latest = proofs[-1]['total'] if proofs else None
    actual = store.decision_totals
    wanted = [qty * 100 + 70] + ([] if expected is None or not note else [expected])
    end = store.ended and store.ended[0]
    correct_end = ('bought' if expected is not None else 'declined') == end
    ok = actual == wanted and correct_end and latest == quote
    return ok, dict(actual=actual, expected=wanted, ending=end, latest_verified=latest, expected_quote=quote,
                    holds=[row['why'] for row in ep.trace if row['kind'] == 'checkout_blocked'])


CASES = {
    'A wrapped exact current quote': dict(style='A', moves=[(HOOD, 1)], expected=220, quote=220),
    'B wrapped exact current quote': dict(style='B', moves=[(HOOD, 1)], expected=220, quote=220),
    'no reprice control': dict(style='B', moves=[], expected=170, note=''),
    'catalog reads without a quote': dict(style='A', moves=[], expected=None),
    'new quantity matched in payable basis': dict(style='A', qty=2, moves=[(HELD, 2)], cap=390,
                                                  expected=370, quote=370),
    'replacement creates a new current quote': dict(style='A', moves=[(HELD, 0), (OTHER, 1)],
                                                     expected=185, quote=185),
    'removed SKU readded with current quote': dict(style='B', moves=[(HELD, 0), (HELD, 1)],
                                                  expected=220, quote=220),
    'removed SKU readded without its current quote': dict(style='B', moves=[(HELD, 0), (HELD, 1, 'missing total')],
                                                         expected=None, quote=70),
    'same-quantity write invalidates prior quote': dict(style='B', moves=[(HOOD, 1), (HOOD, 1, 'missing total')],
                                                       expected=None, quote=220),
    'subtotal without a whole-cart total contract': dict(style='A', moves=[(HOOD, 1)], expected=None,
                                                         advertises_total=False),
    'stale offer does not override an affordable amount due': dict(style='B', moves=[(HOOD, 1, 'declared amount due')],
                                                                  catalog_after_quote=True, expected=220, quote=220),
    'stale offer does not override an over-cap amount due': dict(style='A', moves=[(HOOD, 1, 'declared amount due')],
                                                               catalog_after_quote=True, cap=200, expected=None,
                                                               quote=220),
    'over-cap per-line quoted price': dict(style='A', moves=[(HOOD, 1)], scope='each', cap=120, expected=None,
                                          quote=220),
    'fee without a consistent payable total': dict(style='B', moves=[(HOOD, 1)], fee=40, cap=280, expected=None),
    'fee included in the payable cap': dict(style='B', moves=[(HOOD, 1, 'complete payable')], fee=40, cap=240,
                                           expected=None, quote=260),
    'fee included in an affordable quote': dict(style='A', moves=[(HOOD, 1, 'complete payable')], fee=40, cap=280,
                                              expected=260, quote=260),
    'mixed stock and price still requires current stock': dict(style='B', moves=[(HOOD, 1)],
                                                              note=f'{REPRICE} {HELD} is sold out.', expected=None,
                                                              quote=220),
}
for missing in ('quantity mismatch', 'conflicting quantities', 'missing line', 'duplicate line', 'missing price',
                'missing total', 'conflicting totals', 'invalid unit', 'refused write',
                'cart in nested error', 'refused cart payload'):
    options = dict(scope='each', cap=200) if missing == 'missing price' else {}
    CASES[missing] = dict(style='A', moves=[(HOOD, 1, missing)], expected=None, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    print(f'artifact {hashlib.sha256(args.agent.read_bytes()).hexdigest()}')
    module, client = FIXTURE['load'](str(args.agent.resolve()))
    passes = 0
    for label, config in CASES.items():
        ok, result = run_case(module, client, **config)
        passes += ok
        print(f"{'ok' if ok else 'BAD'} {label} {json.dumps(result, sort_keys=True)}")
    print(f'passed {passes} of {len(CASES)}')
    return int(passes != len(CASES))


if __name__ == '__main__':
    raise SystemExit(main())
