"""Check when a quantity-only view can coexist with a current payment receipt."""
import argparse
from pathlib import Path
import runpy

checkout = runpy.run_path(str(Path(__file__).with_name('v22_checkout.py')), run_name='local')
blue = checkout['BLUE']


def run(source, case, expected):
    _, _, ep, store = checkout['episode'](source, price=1500, steps=7)
    ep.brief['budget_unit'] = 'US cents'
    original = store.cart_state
    if case == 'new item cap':
        ep.take_note(['For the cardigan: I can spend at most 1499 US cents.'])
    if case == 'affordable item cap':
        ep.take_note(['For the cardigan: I can spend at most 1500 US cents.'])
    if case == 'price refusal':
        ep.checkout_quote_start = (ep.cart_at, {blue: 1})
        ep.checkout_quote_pending = True
    if case == 'lower total cap':
        ep.budget = 1499

    def snapshot():
        view = {'lines': [{'item_id': blue, 'quantity': 1}]}
        if case == 'unresolved charge':
            view['mandatory_fee'] = 'to be calculated'
        if case == 'foreign':
            view['total'] = {'currency': 'EUR', 'amount': 10}
        if case == 'different price':
            view['lines'][0]['price'] = 2500
        if case == 'different quantity':
            view['lines'][0]['quantity'] = 2
        return view

    # Keep every refresh on the same restricted view. Checkout still charges
    # the store's actual amount and uses its normal terminal response.
    store.cart_state = snapshot
    call = {'id': 'view', 'function': {'name': ep.roles['cart_view'], 'arguments': {}}}
    ep.call_reply([call], 0, call, {})
    assert store.calls[-1] == 'cart_show'
    held = ep.purchase_hold()
    if not held:
        store.cart_state = original
        ep.act(ep.roles['buy'], ep.brief['buy_args'])
    if not ep.finished:
        ep.act(ep.roles['refuse'], ep.brief['refuse_args'])
    charges = [action for action in store.calls if action.startswith('checkout')]
    ending = ('bought', {blue: 1}) if expected else ('declined', {})
    ok = store.ended == ending and charges == (['checkout 1500'] if expected else [])
    if expected:
        ok &= store.calls == ['cart_show', 'checkout 1500']
    print('ok' if ok else 'BAD', case, store.calls, held)
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    cases = ['same order', 'affordable item cap', 'new item cap', 'lower total cap', 'price refusal',
             'unresolved charge', 'foreign', 'different price', 'different quantity']
    results = [run(args.source.resolve(), case, case in cases[:2]) for case in cases]
    print('passed', sum(results), 'of', len(results))
    return int(not all(results))


if __name__ == '__main__':
    raise SystemExit(main())
