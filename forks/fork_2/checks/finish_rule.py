"""Offline cases for the forced finish under all-or-nothing scoring, the older holds' word test, and the code-only pass.

Every task scores 0 or 1 (ORO's scoring), so at the forced finish an order of every item beats ending without a
purchase whenever each item has a candidate its own record does not contradict; a partial basket is never ordered.
"Contradicted" here is the strict reading, except that an own value sharing words with the request (less specific,
such as "single" for "single can or single bottle") is not a contradiction; a disjoint value ("red" for "black", a
multipack for a single) is. The older holds count a word gap on the model's own line only where the shelf states the
requested words. When the model budget is spent with steps left, a code-only pass reads more of an item that has no
candidate before the finish.
Usage: python3 -I checks/finish_rule.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

NEED = 'pack type: single can or single bottle'
COLAS = [('p-q00001', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'}),
         ('p-q00002', 'Cola', 18, {'pack type': 'multipack', 'packaging type': 'cans'})]
SWEATS = [('p-w00001', 'Sweatshirts', 900, {'color': 'red', 'size': 'large'})]


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    results = []

    def setup(rows, items, cart=(), budget=5000):
        return lib['episode'](m, client, listings=[lib['listing'](*r) for r in rows], items=items, budget=budget, cart=cart)

    ep, store = setup(COLAS, [('cola', 'Cola', 1, [NEED])], [('p-q00001', 1)])
    ep.finish()
    results.append(('a less specific line ("single" for "single can or single bottle") is ordered at the forced finish', store.ended and store.ended[0] == 'bought' and store.ended[1].get('p-q00001') == 1, store.ended))

    ep, store = setup(COLAS, [('cola', 'Cola', 1, [NEED])], [('p-q00002', 1)])
    ep.finish()
    results.append(('a contradicted line (a multipack) is not ordered: swapped for the single, or the episode ends', store.ended and (store.ended[0] == 'declined' or not store.ended[1].get('p-q00002')), store.ended))

    items = [('cola', 'Cola', 1, [NEED]), ('sweatshirt', 'Sweatshirts', 1, ['color: black'])]
    ep, store = setup(COLAS + SWEATS, items, [('p-q00001', 1)])
    ep.finish()
    results.append(('an item whose only listing is contradicted ("red" for "black"): no partial order, the episode ends', store.ended and store.ended[0] == 'declined', store.ended))

    items = [('cola', 'Cola', 1, [NEED]), ('sweatshirt', 'Sweatshirts', 1, ['size: large'])]
    ep, store = setup(COLAS + SWEATS, items, [('p-q00001', 1)])
    ep.finish()
    results.append(('a missing item with a fitting listing is filled, and the whole basket is ordered', store.ended and store.ended[0] == 'bought' and store.ended[1].get('p-w00001') == 1 and store.ended[1].get('p-q00001') == 1, store.ended))

    ep, store = setup(COLAS, [('cola', 'Cola', 1, [NEED])], [('p-q00001', 1)])
    held = ep.near_gap('p-q00001')
    results.append(('the older holds do not hold the model\'s "single" line where no listing states "single can"', held is None, held))

    unread = lib['listing']('p-q00003', 'Cola', 70, {'pack type': 'single can', 'packaging type': 'cans'})
    ep, store = setup(COLAS[1:], [('cola', 'Cola', 1, [NEED])], [('p-q00002', 1)])
    store.listings['p-q00003'] = unread
    ep.absorb({'results': [{k: v for k, v in unread.items() if k != 'attributes'}]})
    ep.cost = ep.limits.spend_hard
    if hasattr(ep, 'code_pass'):
        ep.code_pass()
    read = 'p-q00003' in ep.full
    ep.finish()
    results.append(('with the budget spent and steps left, the code-only pass reads an unread listing, and the finish orders it', read and store.ended and store.ended[0] == 'bought' and store.ended[1].get('p-q00003') == 1, (read, store.ended)))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:180])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
