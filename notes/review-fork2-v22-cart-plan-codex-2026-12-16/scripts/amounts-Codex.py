"""Reproduce the held build's response to a late limit and alternate fee and unit fields.

Run from private/oro. Only the local v22 test stores and the pinned source are used.
"""
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import tempfile

controls = runpy.run_path('forks/fork_2/analysis/v22-plan/audit_quote_preservation.py')
fixture = controls['FIXTURE']
mutation = controls['MUTATION']
a, b = controls['HELD'], controls['HOOD']


def limit(module, client, missing, scope):
    listing = fixture['LIB']['listing']
    store = controls['REFRESH']['Store'](
        [listing(a, 'Cardigans', 100, {'color': 'blue'}), listing(b, 'Hoodies', 70, {'color': 'black'})],
        {'note': f'The price of {a} has risen.', 'payable_prices': {a: 150}, 'missing_line_prices': missing})
    ep = fixture['episode'](module, client, store, [('cardigan', 'Cardigans', 1, []), ('hoodie', 'Hoodies', 1, [])],
                            cart=[(a, 1), (b, 1)])
    ep.brief.update(budget_unit='US cents', budget_scope='total')
    ep.budget = 220
    assert ep.act('checkout', {}) and not ep.finished
    update = 'For the cardigan: I can spend at most 130 US cents.'
    if scope == 'before':
        ep.take_note([update])
    ep.act('cart_show', {})
    valid = ep.checkout_quote_checked is not None
    if scope == 'after':
        ep.take_note([update])
    if scope != 'none':
        assert ep.spending_limits['item 1', 'US CENTS']['cap'] == 130
    assert ep.line_payment(a, ep.cart_lines)[0] == (100 if missing else 150)
    assert valid == (not missing or scope != 'before')
    controls['finish'](ep)
    # Pin observed outcomes, including the late-limit defect, for this source only.
    purchased = scope == 'none' or (missing and scope == 'after')
    assert store.checkouts == ([170, 220] if purchased else [170])
    assert store.ended == (('bought', {a: 1, b: 1}) if purchased else ('declined', {}))
    print('prices missing', missing, 'item limit', scope, 'valid on read', valid, 'expected',
          'bought' if scope == 'none' else 'declined', 'actual', store.ended, 'checkout totals', store.checkouts)


class NewWrite(mutation['MutationStore']):
    def current_quote(self):
        quote = super().current_quote()
        if self.after_refusal:
            body = next(iter(quote.values()))
            line = body[self.fields][0]
            assert line[self.line_keys['price']] == 150
            body[self.total_key] = 220 + self.fee
            if self.variant == 'optional':
                body['optional_gift_wrap_fee'] = 40
            elif self.variant == 'itemized':
                body['fees'] = self.fee
            elif self.variant == 'same':
                line['unit_price'] = 150
            elif self.variant in ('equivalent', 'lower', 'foreign'):
                line['unit_price'] = {'currency': 'EUR' if self.variant == 'foreign' else 'USD',
                                      'amount': 1.0 if self.variant == 'lower' else 1.5}
        return quote


def receipt(module, client, variant, cap):
    fee = 40 if variant in ('itemized', 'delivery') else 0
    store = NewWrite('B', mutation['REPRICE'], fee)
    store.variant = variant
    ep = mutation['episode'](module, client, store, cap, 'total', 1, True)
    tool = next(t['function'] for t in ep.tools if t['function']['name'] == store.cart_tool)
    tool['description'] += (' The total includes fees. fees is the combined mandatory fees, '
                            'including the delivery_fee component. optional_gift_wrap_fee is an unselected option. '
                            'unit_price and list_price here both denote the price charged per unit. '
                            'The implied denomination is US cents.')
    mutation['set_quantity'](ep, store, a, 1)
    mutation['set_quantity'](ep, store, b, 1)
    assert ep.act(ep.roles['buy'], ep.brief['buy_args']) and not ep.finished
    mutation['set_quantity'](ep, store, b, 1)
    controls['finish'](ep)
    expected = variant not in ('lower', 'foreign') and 220 + fee <= cap
    purchased = expected and variant not in ('itemized', 'equivalent')
    assert store.decision_totals == ([170, 220 + fee] if purchased else [170])
    assert store.ended == (('bought', {a: 1, b: 1}) if purchased else ('declined', {}))
    print(variant, 'cap', cap, 'expected', 'bought' if expected else 'declined', 'actual',
          store.ended, 'checkout totals', store.decision_totals)


source = subprocess.check_output(['git', 'show', '97b8f55bf:forks/fork_2/agent.py'])
assert sha256(source).hexdigest() == '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e'
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'agent.py'
    path.write_bytes(source)
    model, client = fixture['load'](str(path))
    for missing in (True, False):
        for scope in ('none', 'before', 'after'):
            limit(model, client, missing, scope)
    for variant, cap in [('delivery', 260), ('delivery', 259), ('itemized', 260), ('itemized', 259),
                         ('optional', 220), ('same', 220), ('equivalent', 220), ('lower', 220),
                         ('foreign', 220), ('equivalent', 219)]:
        receipt(model, client, variant, cap)
