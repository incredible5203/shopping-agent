"""Paired offline checkout controls for the December 16 fork_2 plan.
Run from private/oro. The assertions reproduce the two pinned sources,
including the observed wrong orders. The expected safe decisions are printed.
"""
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import tempfile

fork = Path('forks/fork_2')
quotes = runpy.run_path(str(fork / 'analysis/v22-plan/audit_quote_preservation.py'))
mutation = quotes['MUTATION']
fixture = quotes['FIXTURE']
coat, hoodie = quotes['HELD'], quotes['HOOD']
basket = {coat: 1, hoodie: 1}


class InitialFee(mutation['MutationStore']):
    """An ordinary write shows the charge including the mandatory delivery fee."""
    def cart_state(self):
        view = super().cart_state()
        assert not self.after_refusal
        view['total'] += self.fee
        return view

    def current_quote(self):
        wrapped = super().current_quote()
        data = next(iter(wrapped.values()))
        if self.fee:
            data['delivery_fee'] = self.fee
        key = 'payable_total' if self.style == 'A' else self.total_key
        self.displayed = data[key] = self.cart_state()['total']
        return wrapped


def first_checkout(module, client, style, fee, cap):
    store = InitialFee(style, '', fee)
    ep = mutation['episode'](module, client, store, cap, 'total', 1, True)
    for sku in basket:
        mutation['set_quantity'](ep, store, sku, 1)
    assert ep.cart_lines == store.cart == basket and store.displayed == 170 + fee
    calculated = ep.payable_amount(ep.cart_lines)[0]
    quotes['finish'](ep)
    expect = 'bought' if 170 + fee <= cap else 'declined'
    print(style, 'initial cap', cap, 'fee', fee, 'displayed', store.displayed, 'agent', calculated,
          'expected', expect, 'actual', store.ended, 'checkout totals', store.decision_totals)
    assert calculated == 170
    assert store.ended == (('bought', basket) if cap >= 170 else ('declined', {}))
    assert store.decision_totals == ([170 + fee] if cap >= 170 else [])


class AliasRead(quotes['REFRESH']['Store']):
    """Add a second unit-price field to the same post-refusal cart row."""
    def respond(self, envelope):
        reply = super().respond(envelope)
        if self.checkouts and envelope['action']['name'] == 'cart_show':
            for line in reply['observation']['lines']:
                if line['item_id'] == coat and self.alias is not None:
                    line['unit_price'] = self.alias
        return reply


def retry(module, client, alias):
    listing = fixture['LIB']['listing']
    store = AliasRead([listing(coat, 'Cardigans', 100, {'color': 'blue'}),
                       listing(hoodie, 'Hoodies', 70, {'color': 'black'})],
                      {'note': f'The price of {coat} has risen.', 'payable_prices': {coat: 150}})
    store.alias = alias
    ep = fixture['episode'](module, client, store, [('cardigan', 'Cardigans', 1, []),
                                                  ('hoodie', 'Hoodies', 1, [])], cart=list(basket.items()))
    ep.brief['budget_unit'] = 'US cents'
    ep.record_spending('For the cardigan: I can spend at most 130 US cents.', 'brief')
    assert ep.act('checkout', {}) and not ep.finished
    quotes['finish'](ep)
    view = store.quote_reads[-1]
    row = next(line for line in view['lines'] if line['item_id'] == coat)
    assert row['price'] == 150 and row.get('unit_price') == alias and view['total'] == 220
    print('retry item cap 130 price 150 unit_price', alias, 'expected declined actual', store.ended,
          'checkout totals', store.checkouts)
    assert store.checkouts == ([170, 220] if alias == 100 else [170])
    assert store.ended == (('bought', basket) if alias == 100 else ('declined', {}))


with tempfile.TemporaryDirectory() as directory:
    for rev, digest in [('dd58245f9', '14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'),
                        ('97b8f55bf', '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e')]:
        path = Path(directory) / f'{rev}.py'
        code = subprocess.check_output(['git', 'show', f'{rev}:forks/fork_2/agent.py'])
        assert sha256(code).hexdigest() == digest
        print(rev, digest)
        path.write_bytes(code)
        agent, proxy = fixture['load'](str(path))
        for wrapper in ('A', 'B'):
            for fee, cap in [(0, 170), (40, 169), (40, 190), (40, 210)]:
                first_checkout(agent, proxy, wrapper, fee, cap)
        for additional_price in (None, 150, 100):
            retry(agent, proxy, additional_price)
