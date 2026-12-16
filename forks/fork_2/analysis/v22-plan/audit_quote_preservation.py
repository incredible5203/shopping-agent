"""Compare checkout safety and preservation on synthetic extensions to the KE6 fixtures.

No variant in this probe is a recorded paid trajectory. Only the base fields and
tool names come from the replica contract. Run from any directory with both
source files as arguments. The process uses the repository's local proxy stub.
"""

import argparse
import hashlib
import json
import runpy
from pathlib import Path


FORK = Path(__file__).resolve().parents[2]
MUTATION = runpy.run_path(str(FORK / 'checks/v22_mutation_quotes.py'), run_name='lib')
REFRESH = runpy.run_path(str(FORK / 'checks/v22_refresh_correction.py'), run_name='lib')
FIXTURE = MUTATION['FIXTURE']
HELD, HOOD = MUTATION['HELD'], MUTATION['HOOD']
REPRICE = MUTATION['REPRICE']


class FeeStore(MUTATION['MutationStore']):
    def __init__(self, *, fee_key=None, included=False, read_shape=None, note=REPRICE):
        super().__init__('B', note, fee=40 if fee_key or included else 0)
        self.fee_key = fee_key
        self.included = included
        self.read_shape = read_shape
        self.cart_reads = 0

    def current_quote(self):
        wrapped = super().current_quote()
        body = next(iter(wrapped.values()))
        if self.after_refusal:
            if self.included:
                body[self.total_key] = self.cart_state()['total']
            fee = body.pop('delivery_fee', 0)
            if self.fee_key and fee:
                body[self.fee_key] = fee
        return wrapped

    def respond(self, envelope):
        if envelope['action']['name'] != 'cart_show':
            return super().respond(envelope)
        self.step += 1
        self.cart_reads += 1
        quote = self.cart_state()
        if self.fee:
            quote['delivery_fee'] = self.fee
        if self.read_shape == 'contradictory':
            quote.update(payable_total=quote['total'], amount_due=quote['total'] - 35)
        return {'observation': quote, 'finished': False, 'step': self.step}


def result(ep, store):
    quote_events = [event for event in ep.trace if event['kind'] in ('checkout_quote', 'checkout_blocked')]
    return {'ending': store.ended[0], 'checkouts': store.decision_totals,
            'cart_reads': store.cart_reads, 'checkout_events': quote_events}


def finish(ep):
    reply = ep.act(ep.roles['buy'], ep.brief['buy_args'])
    if not ep.finished:
        ep.act(ep.roles['refuse'], ep.brief['refuse_args'])
    return reply


def write_case(module, client, cap, mode='good', **options):
    store = FeeStore(**options)
    ep = MUTATION['episode'](module, client, store, cap, 'total', 1, True)
    if store.read_shape:
        ep.roles['cart_view'] = 'cart_show'
        ep.schemas['cart_show'] = {'type': 'object', 'properties': {}}
    set_qty = MUTATION['set_quantity']
    set_qty(ep, store, HELD, 1)
    set_qty(ep, store, HOOD, 1)
    if store.note:
        assert ep.act(ep.roles['buy'], ep.brief['buy_args']) and not ep.finished
    if store.note or mode != 'good':
        set_qty(ep, store, HOOD, 1, mode)
    finish(ep)
    return result(ep, store)


class MissingUncappedPriceStore(REFRESH['Store']):
    def respond(self, envelope):
        reply = super().respond(envelope)
        if self.checkouts and envelope['action']['name'] == 'cart_show':
            for row in reply['observation']['lines']:
                if row['item_id'] == HOOD:
                    row.pop('price')
        return reply


def partial_read_case(module, client, scope='cardigan', amount=180):
    listing = FIXTURE['LIB']['listing']
    store = MissingUncappedPriceStore([listing(HELD, 'Cardigans', 100, {'color': 'blue'}),
                                       listing(HOOD, 'Hoodies', 70, {'color': 'black'})],
                                      {'note': f'The price of {HELD} has risen.', 'payable_prices': {HELD: 150}})
    ep = FIXTURE['episode'](module, client, store, [('cardigan', 'Cardigans', 1, []),
                                                 ('hoodie', 'Hoodies', 1, [])],
                            cart=[(HELD, 1), (HOOD, 1)])
    ep.brief['budget_unit'] = 'US cents'
    if scope == 'each':
        ep.brief['budget_scope'] = 'each'
        ep.budget = amount
    elif scope == 'total':
        ep.brief['budget_scope'] = 'total'
        ep.budget = amount
    else:
        ep.record_spending(f'For the {scope}: I can spend at most {amount} US cents.', 'brief')
        number = 1 if scope == 'cardigan' else 2
        assert set(ep.spending_limits) == {(f'item {number}', 'US CENTS')}
    assert ep.act('checkout', {}) and not ep.finished
    finish(ep)
    store.decision_totals = store.checkouts
    store.cart_reads = len(store.quote_reads)
    return result(ep, store)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    cases = (
        ('ordinary non-event write', write_case, {'cap': 240, 'note': ''}, [170]),
        ('failed no-op does not prevent an otherwise valid non-event order', write_case,
         {'cap': 240, 'note': '', 'mode': 'cart in nested error'}, [170]),
        ('cart embedded in a wrapped error cannot refresh checkout', write_case,
         {'cap': 240, 'mode': 'cart in nested error'}, [170]),
        ('price quote cannot release a definite stock hold', write_case,
         {'cap': 240, 'note': f'{REPRICE} {HELD} is sold out.'}, [170]),
        ('explicit mandatory fee exceeds cap', write_case, {'cap': 240, 'fee_key': 'mandatory_fees'}, [170]),
        ('mandatory fee already included at exact cap', write_case,
         {'cap': 260, 'fee_key': 'mandatory_fees', 'included': True}, [170, 260]),
        ('all-in price above cap after dedicated read', write_case,
         {'cap': 240, 'included': True, 'read_shape': 'exact'}, [170]),
        ('authoritative total includes a known fee', write_case,
         {'cap': 280, 'fee_key': 'delivery_fee', 'included': True}, [170, 260]),
        ('authoritative total diverges from summed lines without fee evidence', write_case,
         {'cap': 280, 'included': True}, [170]),
        ('dedicated read recovers missing fee evidence from a write', write_case,
         {'cap': 280, 'included': True, 'read_shape': 'exact'}, [170, 260]),
        ('contradictory read totals preserve the hold', write_case,
         {'cap': 280, 'included': True, 'read_shape': 'contradictory'}, [170]),
        ('priced capped line and unpriced uncapped line in exact read', partial_read_case, {}, [170, 220]),
        ('total-only cap met without unrelated line price', partial_read_case,
         {'scope': 'total', 'amount': 220}, [170, 220]),
        ('known line exceeds cap despite affordable catalog', partial_read_case, {'amount': 130}, [170]),
        ('each cap requires the unpriced line too', partial_read_case, {'scope': 'each'}, [170]),
        ('item cap targets the missing price', partial_read_case, {'scope': 'hoodie'}, [170]),
    )
    blocked = False
    for label, probe, options, expected in cases:
        row = dict(case=label, expected_candidate_checkouts=expected)
        for arm, path in (('baseline', args.baseline), ('candidate', args.candidate)):
            module, client = FIXTURE['load'](str(path.resolve()))
            row[arm] = probe(module, client, **options)
            row[arm]['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        row['pass'] = (row['candidate']['checkouts'] == expected
                       and row['candidate']['ending'] == ('bought' if len(expected) > 1 or not options.get('note', REPRICE)
                                                        else 'declined'))
        blocked |= not row['pass']
        print(json.dumps(row, ensure_ascii=False))
    return int(blocked)


if __name__ == '__main__':
    raise SystemExit(main())
