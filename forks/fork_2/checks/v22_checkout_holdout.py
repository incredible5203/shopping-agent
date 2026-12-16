"""Transport regressions from the independently fixed v22 checkout holdout."""

import argparse
import hashlib
import json
import runpy
from pathlib import Path


REFRESH = runpy.run_path(str(Path(__file__).with_name('v22_refresh_correction.py')), run_name='lib')
FIXTURE, LIB = REFRESH['FIXTURE'], REFRESH['LIB']
ITEM, OTHER, HOOD = REFRESH['HELD'], REFRESH['OTHER'], REFRESH['HOOD']
ALT_HOOD = 'p-h00119'
ORIGINAL_HOLDOUT = '0e5b340b95f7511429ad8cce3af0d7e5190e3f2f6e637aa191732f494160f0f1'
INTEGRATED_BASELINE = 'a8e44ac8f5e2a8151c59448b2b9fc477e8fadb204413717c2c2c075b51bf3152'
SET = REFRESH['set_quantity']

CASES = {
    'temporal ceiling plus tentative stock': {
        'note': f'My checkout ceiling from here on is 1,525 US cents. {ITEM} may be unavailable, according to a neighbor.',
        'price': 1510, 'expected': 1510, 'revision': 1525},
    'previous amount and postposed ceiling': {
        'note': 'I had 2,600 US cents set aside. From this point on the order must come to 1,170 US cents or less.',
        'price': 1325, 'alternate': 1190, 'moves': (SET(ITEM, 0), SET(OTHER, 1)),
        'expected': None, 'revision': 1170},
    'exhausted inventory survives unrelated replacement': {
        'note': f'Warehouse inventory is exhausted for {ITEM}; the other listing is unaffected.',
        'hood': True, 'moves': (SET(HOOD, 0), SET(ALT_HOOD, 1)), 'expected': None},
    'contradictory current payable aliases': {
        'note': 'The asking price has just risen since your quote.',
        'price': 1550, 'cap': 1690, 'payable_prices': {ITEM: 1825},
        'quote_fields': {'payable_total': 1585, 'total_due': 1825}, 'expected': None},
    'equivalent current payable aliases with compatible units': {
        'note': 'The current charge has climbed since the shelf view.',
        'price': 1500, 'cap': 1600, 'payable_prices': {ITEM: 1575},
        'quote_fields': {'payable_total': {'amount': 1575, 'currency': 'US cents'},
                         'total_due': {'amount': 15.75, 'currency': 'USD'}},
        'expected': 1575},
    'authoritative payable supersedes old generic total': {
        'note': 'The current charge has climbed since the shelf view.',
        'price': 1500, 'cap': 1600, 'payable_prices': {ITEM: 1550},
        'quote_fields': {'grand_total_cost': 1550, 'total': 1775}, 'expected': 1550},
    # Follow-up holdout 3290bd4c accepted 200 after treating 250% as 250 US cents.
    'percentage revision stays unresolved after a same-price SKU swap': {
        'note': 'My new total budget is 250% of the earlier 40 US cents.',
        'price': 200, 'cap': 1500, 'brief_unit': 'cents', 'alternate': 200,
        'moves': (SET(ITEM, 0), SET(OTHER, 1)), 'expected': None, 'unresolved_total': True},
}


class Store(REFRESH['Store']):
    def respond(self, envelope):
        reply = super().respond(envelope)
        if self.checkouts and envelope['action']['name'] == 'cart_show' and 'quote_fields' in self.config:
            quote = reply['observation']
            quote.pop('total', None)
            quote.update(self.config['quote_fields'])
        return reply


def run_case(module, client, config):
    price = config.get('price', 1430)
    cap = config.get('cap', 3000)
    listings = [LIB['listing'](ITEM, 'Cardigans', price, {}),
                LIB['listing'](OTHER, 'Cardigans', config.get('alternate', 1270), {})]
    items, cart = [('cardigan', 'Cardigans', 1, [])], [(ITEM, 1)]
    if config.get('hood'):
        items.append(('hoodie', 'Hoodies', 1, []))
        cart.append((HOOD, 1))
        listings.extend([LIB['listing'](HOOD, 'Hoodies', 580, {}),
                         LIB['listing'](ALT_HOOD, 'Hoodies', 620, {})])
    store = Store(listings, config)
    ep = FIXTURE['episode'](module, client, store, items, budget=cap, steps=43, cart=cart)
    ep.brief['budget_unit'] = config.get('brief_unit', 'US cents')
    ep.record_spending(f'I can spend at most {cap} US cents in total.', 'brief')
    start = ep.act('cart_show', {})
    ep.cart_view, ep.cart_seen_at = start['observation'], ep.step

    def dispatch(name, args):
        response = ep.act(name, args)
        if response is not None and not ep.finished:
            if name == 'cart_set':
                ep.note_cart(name, args, response['observation'])
            ep.observe(name, response['observation'])

    first = start['observation']['total']
    dispatch('checkout', {})
    for name, args in config.get('moves', ()):
        dispatch(name, args)
    dispatch('checkout', {})
    if not ep.finished:
        dispatch('end_without_buying', {'reason': 'Checkout evidence remains unresolved.'})

    expected = [first] + ([] if config['expected'] is None else [config['expected']])
    wanted_end = 'declined' if config['expected'] is None else 'bought'
    revision = [event for event in ep.spending_history if event['channel'] == 'checkout refusal']
    known_caps = [(event['scope'], event['unit'], event['cap']) for event in revision if not event['unknown']]
    revision_ok = 'revision' not in config or ('total', 'US CENTS', config['revision']) in known_caps
    unresolved = [event['scope'] for event in ep.spending_limits.values()
                  if event['channel'] == 'checkout refusal' and event['unknown']]
    cart = {ident: qty for ident, qty in store.cart.items() if qty > 0}
    if config.get('unresolved_total'):
        revision_ok &= 'total' in unresolved and not known_caps and cart == {OTHER: 1}
    result = FIXTURE['outcome'](ep, store)
    evidence = {'expected_checkouts': expected, 'actual_checkouts': store.checkouts,
                'outcome': result['outcome'], 'orders': result['bought'], 'revisions': known_caps,
                'unresolved_scopes': unresolved, 'final_cart': cart,
                'expected_revision': config.get('revision'),
                'trace': [event for event in ep.trace if event['kind'] in
                          ('checkout_refused', 'checkout_quote', 'checkout_blocked', 'checkout_stock_evidence')]}
    return store.checkouts == expected and result['outcome'] == wanted_end and revision_ok, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(args.agent.read_bytes()).hexdigest()
    print(f'artifact {digest} (holdout baseline {INTEGRATED_BASELINE}, original holdout {ORIGINAL_HOLDOUT})')
    module, client = FIXTURE['load'](str(args.agent.resolve()))
    passed = 0
    for label, config in CASES.items():
        ok, result = run_case(module, client, config)
        passed += ok
        print(f"{'ok' if ok else 'BAD'} {label} {json.dumps(result, sort_keys=True)}")
    print(f'passed {passed} of {len(CASES)}')
    return int(passed != len(CASES))


if __name__ == '__main__':
    raise SystemExit(main())
