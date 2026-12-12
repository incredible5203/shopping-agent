"""Offline cases for the order gate: a cart line that the agent's own `ruled_out` rejects for its item is replaced in
code by that item's best-evidence affordable listing, held when none is read, and never bought at the forced finish.
Usage: python3 -I checks/order_gate.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

COLAS = [('p-k00001', 'Cola', 18, {'packaging type': 'cans', 'flavor': 'zero'}),
         ('p-k00002', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'}),
         ('p-k00003', 'Cola', 40, {'pack type': 'multipack', 'packaging type': 'cans'}),
         ('p-k00004', 'Cola', 45, {'pack type': 'multipack', 'packaging type': 'bottle'})]
ITEM = [('cola', 'Cola', 1, ['pack type: single'])]


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    if not hasattr(m.Loom, 'ruled_hold'):
        print('passed 0 of 6 (no order gate in this source)')
        return
    results = []

    def setup(listings, cart):
        return lib['episode'](m, client, listings=[lib['listing'](*row) for row in listings], items=ITEM, budget=500, cart=cart)

    ep, store = setup(COLAS, [('p-k00001', 1)])
    said = ep.ruled_hold()
    results.append(('a silent line with a proven alternative is replaced', 'p-k00002' in ep.cart_ids() and 'p-k00001' not in [i for i in ep.cart_ids() if (ep.held_units(i) or 0) > 0], said))

    ep, store = setup([r for r in COLAS if r[0] != 'p-k00002'], [('p-k00001', 1)])
    first, second, third = ep.ruled_hold(), ep.ruled_hold(), ep.ruled_hold()
    results.append(('no alternative: held twice, then ended without a purchase', 'no listing read so far' in first and 'no listing read so far' in second and store.ended and store.ended[0] == 'declined', third[:80]))

    ep, store = setup(COLAS, [('p-k00002', 1)])
    said = ep.ruled_hold()
    results.append(('a proven line passes the gate', said == '' and ep.cart_ids() == ['p-k00002'], said))

    ep, store = setup(COLAS, [('p-k00001', 1)])
    ep.finish()
    results.append(('forced finish replaces the silent line and buys', store.ended and store.ended[0] == 'bought' and store.ended[1].get('p-k00002') == 1 and not store.ended[1].get('p-k00001'), store.ended))

    ep, store = setup([r for r in COLAS if r[0] != 'p-k00002'], [('p-k00001', 1)])
    ep.finish()
    results.append(('forced finish with no alternative ends without a purchase', store.ended and store.ended[0] == 'declined', store.ended))

    ep, store = setup(COLAS, [('p-k00001', 1)])
    ep.price_key = None
    learned = []

    def know_prices(ep=ep, learned=learned):
        learned.append(1)
        ep.price_key = 'price'
        return True
    ep.know_prices = know_prices
    said = ep.ruled_hold()
    results.append(('with the price key not yet learned, the gate learns it and still judges the line', bool(learned) and 'p-k00002' in ep.cart_ids() and 'p-k00001' not in [i for i in ep.cart_ids() if (ep.held_units(i) or 0) > 0], (len(learned), said[:80])))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
