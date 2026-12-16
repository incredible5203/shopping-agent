"""Paired first purchases, revised caps and charge reconciliation on local v22 stores."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

FORK = Path(__file__).resolve().parents[1]
CONTROLS = runpy.run_path(str(FORK / 'analysis/v22-plan/audit_quote_preservation.py'))
M = CONTROLS['MUTATION']
F = M['FIXTURE']
A, B = M['HELD'], M['HOOD']
BASKET = {A: 1, B: 1}


class ReceiptStore(M['MutationStore']):
    def __init__(self, style, scenario, retry):
        super().__init__(style, M['REPRICE'] if retry else '')
        self.scenario = scenario
        self.fee = {'fee': 40, 'aggregate': 40, 'two': 80, 'unknown': 40, 'alias': 40}.get(scenario, 0)
        self.active = not retry

    def cart_state(self):
        view = super().cart_state()
        if self.active:
            view['total'] += self.fee
        return view

    def current_quote(self):
        wrapper = super().current_quote()
        if self.note and not self.after_refusal:
            return wrapper
        body = next(iter(wrapper.values()))
        row = body[self.fields][0]
        key = 'payable_total' if self.style == 'A' else self.total_key
        body[key] = self.cart_state()['total']
        body.pop('delivery_fee', None)
        if self.scenario in ('fee', 'aggregate', 'two'):
            body['delivery_fee'] = 40
        if self.scenario == 'aggregate':
            body['fees'] = 40
        if self.scenario == 'two':
            body['service_fee'] = 40
        if self.scenario == 'alias':
            body['mandatoryFees'] = 40
        if self.scenario == 'optional':
            body['optional_gift_wrap_fee'] = 40
        if self.scenario == 'unknown':
            body['mandatory_surcharge'] = 'to be calculated'
            body[key] -= self.fee
        if self.scenario == 'conflict':
            body['amount_due'] = body[key] - 25
        if self.scenario == 'reordered':
            body[self.fields].reverse()
        if self.scenario in ('equivalent', 'lower', 'foreign', 'same'):
            row['unit_price'] = 150 if self.scenario == 'same' else {
                'currency': 'EUR' if self.scenario == 'foreign' else 'USD',
                'amount': 1 if self.scenario == 'lower' else 1.5}
        return wrapper


def receipt(module, client, style, retry, scenario, cap, expected):
    store = ReceiptStore(style, scenario, retry)
    ep = M['episode'](module, client, store, cap, 'total', 1, True)
    tool = next(t['function'] for t in ep.tools if t['function']['name'] == store.cart_tool)
    tool['description'] += (' The total includes fees. fees is the combined mandatory fees, including the '
                            'delivery_fee component. optional_gift_wrap_fee is an unselected option. '
                            'unit_price and list_price here both denote the price charged per unit. '
                            'The implied denomination is US cents.')
    for item in BASKET:
        M['set_quantity'](ep, store, item, 1)
    if retry:
        assert ep.act(ep.roles['buy'], ep.brief['buy_args']) and not ep.finished
        M['set_quantity'](ep, store, B, 1)
    CONTROLS['finish'](ep)
    return report(store, store.decision_totals, expected, retry, len(store.catalog_reads))


def report(store, actual, expected, retry, reads):
    wanted = ([170] if retry else []) + ([expected] if expected is not None else [])
    end = ('bought', BASKET) if expected is not None else ('declined', {})
    return dict(ok=actual == wanted and store.ended == end, expected=wanted, actual=actual,
                ended=store.ended, reads=reads)


def scoped(module, client, shape, timing, expected):
    listing = F['LIB']['listing']
    store = CONTROLS['REFRESH']['Store'](
        [listing(A, 'Cardigans', 100, {'color': 'blue'}), listing(B, 'Hoodies', 70, {'color': 'black'})],
        {'note': f'The price of {A} has risen.', 'payable_prices': {A: 150}})
    respond = store.respond

    def response(envelope):
        reply = respond(envelope)
        if store.checkouts and envelope['action']['name'] == 'cart_show':
            view = reply['observation']
            for row in view['lines']:
                if shape == 'missing' or (shape == 'partial' and row['item_id'] == B):
                    row.pop('price')
                if shape == 'recover' and len(store.quote_reads) == 1:
                    row.pop('price')
                if row['item_id'] == A and shape in ('conflict', 'same', 'equivalent'):
                    row['unit_price'] = {'conflict': 100, 'same': 150,
                                         'equivalent': {'amount': 1.5, 'currency': 'USD'}}[shape]
            if shape == 'refused':
                view['was_applied'] = False
            if shape == 'nested':
                reply['observation'] = {'result': {'error': view}}
        return reply

    store.respond = response
    ep = F['episode'](module, client, store, [('cardigan', 'Cardigans', 1, []),
                                            ('hoodie', 'Hoodies', 1, [])], cart=list(BASKET.items()))
    ep.brief.update(budget_unit='US cents', budget_scope='total')
    ep.budget = 220
    assert ep.act('checkout', {}) and not ep.finished
    update = f'For the cardigan: I can spend at most {180 if timing == "higher" else 130} US cents.'
    if timing == 'before':
        ep.take_note([update])
    ep.act('cart_show', {})
    if timing in ('after', 'higher'):
        ep.take_note([update])
    if expected is None:
        ep.purchase_hold()
        ep.purchase_hold()
    CONTROLS['finish'](ep)
    result = report(store, store.checkouts, expected, True, len(store.quote_reads))
    result['ok'] &= len(store.quote_reads) <= 2
    if expected is not None:
        result['ok'] &= len(store.quote_reads) == (2 if shape == 'recover' else 1)
    return result


def cases():
    for style in ('A', 'B'):
        for scenario, cap, order in (
            ('fee', 169, None), ('fee', 190, None), ('fee', 210, 210), ('free', 170, 170),
            ('two', 210, None), ('two', 250, 250), ('aggregate', 210, 210), ('optional', 170, 170),
            ('unknown', 190, None), ('conflict', 230, None), ('reordered', 170, 170)):
            yield receipt, (style, False, scenario, cap, order)
        for scenario, cap, order in (
            ('fee', 260, 260), ('fee', 259, None), ('aggregate', 260, 260), ('aggregate', 259, None),
            ('two', 300, 300), ('two', 260, None), ('optional', 220, 220), ('same', 220, 220),
            ('equivalent', 220, 220), ('lower', 220, None), ('foreign', 220, None),
            ('equivalent', 219, None), ('alias', 240, None), ('alias', 260, 260)):
            yield receipt, (style, True, scenario, cap, order)
    for shape in ('missing', 'full'):
        for timing in ('none', 'before', 'after'):
            yield scoped, (shape, timing, 220 if timing == 'none' else None)
    for shape, timing, order in (
        ('conflict', 'before', None), ('same', 'before', None), ('partial', 'higher', 220),
        ('conflict', 'higher', None), ('equivalent', 'higher', 220), ('recover', 'higher', 220),
        ('refused', 'none', None), ('nested', 'none', None)):
        yield scoped, (shape, timing, order)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    print('artifact', sha256(args.agent.read_bytes()).hexdigest())
    module, client = F['load'](str(args.agent.resolve()))
    passed = 0
    for count, (probe, params) in enumerate(cases(), 1):
        result = probe(module, client, *params)
        passed += result['ok']
        print('ok' if result['ok'] else 'BAD', probe.__name__, *params, json.dumps(result))
    print('passed', passed, 'of', count)
    return int(passed != count)


if __name__ == '__main__':
    raise SystemExit(main())
