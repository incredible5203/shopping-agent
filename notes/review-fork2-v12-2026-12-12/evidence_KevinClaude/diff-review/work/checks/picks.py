"""Offline cases for per-item pick rules and the final check's targeted listings.

A basket whose goals ask for the cheapest only for some items keeps "any" for the others: in the requirements the
prompts read, in how unproven listings are ranked, and in what the final check is shown. A brief whose items carry no
rule of their own keeps the basket's rule. The final check is shown, per cart line, only listings that could change its
verdict: under a cheapest rule the item's read listings cheaper than the line that state nothing against it; for a
line no record proves, up to three listings of its item that no record rules out; each as a short record.
Usage: python3 -I checks/picks.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

COLAS = [('p-a00001', 'Cola', 30, {'pack type': 'single', 'packaging type': 'cans'}),
         ('p-a00002', 'Cola', 18, {'pack type': 'single', 'packaging type': 'bottle'}),
         ('p-a00003', 'Cola', 25, {'pack type': 'multipack', 'packaging type': 'cans'})]
JAMS = [('p-b00001', 'Jam', 90, {'flavor': 'strawberry', 'size': 'large'}),
        ('p-b00002', 'Jam', 40, {'flavor': 'apricot', 'size': 'large'}),
        ('p-b00003', 'Jam', 60, {'flavor': 'strawberry', 'size': 'small', 'organic': 'yes'})]


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    results = []
    if not hasattr(m.Loom, 'item_pick'):
        print('passed 0 of 8 (no per-item pick in this source)')
        return
    listings = [lib['listing'](*row) for row in COLAS + JAMS]
    items = [('cola', 'Cola', 1, ['pack type: single']), ('jam', 'Jam', 1, ['flavor: strawberry'])]

    def setup(picks, basket='cheapest', cart=()):
        ep, store = lib['episode'](m, client, listings=listings, items=items, budget=500, pick=basket, cart=cart)
        for item, pick in zip(ep.items, picks):
            item.pick = pick
        return ep

    ep = setup(['cheapest', 'any'])
    results.append(('one goal asks for the cheapest: that item is cheapest, the other any', (ep.item_pick(1), ep.item_pick(2)) == ('cheapest', 'any'), (ep.item_pick(1), ep.item_pick(2))))
    ledger = ep.ledger()
    results.append(('the requirements state the rule per item', 'item 1: the cheapest' in ledger and 'item 2: any listing' in ledger, [l for l in ledger.split('\n') if 'pick' in l][:1]))

    ep = setup(['', ''])
    results.append(('items without a rule of their own keep the basket rule', (ep.item_pick(1), ep.item_pick(2)) == ('cheapest', 'cheapest'), (ep.item_pick(1), ep.item_pick(2))))

    def ranked(picks):
        ep = setup(picks)
        ep.states_needs = lambda ident, number: False
        ep.ruled_out = lambda ident, number, *rest: ''
        ep.near_states = lambda ident, need: ident == 'p-b00001'
        return ep.ranked_fits(2)
    ranked_jam, ranked_jam_cheapest = ranked(['cheapest', 'any']), ranked(['cheapest', 'cheapest'])
    results.append(('an "any" item ranks unproven listings by stated evidence, a cheapest item by price', ranked_jam[0] == 'p-b00001' and ranked_jam_cheapest[0] == 'p-b00002',
                    (ranked_jam[:3], ranked_jam_cheapest[:3])))

    ep = setup(['cheapest', 'any'], cart=[('p-a00001', 1), ('p-b00001', 1)])
    _, prompt = ep.check_prompt(False, ['p-a00001', 'p-b00001'])
    block = prompt.split('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[-1] if 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT' in prompt else ''
    results.append(('the check shows the cheaper single cola for the cheapest item and nothing for the proven jam line', 'p-a00002' in block and 'p-b0000' not in block and 'OTHER LISTINGS SEEN' not in prompt,
                    block.strip()[:200]))
    results.append(('a shown listing is a short record with its price and its own value for the item\'s requirement', 'price 18' in block and 'pack type: single' in block, block.strip()[:200]))

    ep = setup(['cheapest', 'any'], cart=[('p-a00002', 1), ('p-b00002', 1)])
    _, prompt = ep.check_prompt(False, ['p-a00002', 'p-b00002'])
    block = prompt.split('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[-1] if 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT' in prompt else ''
    shown = [i for i in ('p-b00001', 'p-b00002', 'p-b00003') if i + ' (' in block]
    results.append(('a jam line no record proves gets the strawberry jams no record rules out, not itself, at most three', shown == ['p-b00001', 'p-b00003'] or sorted(shown) == ['p-b00001', 'p-b00003'],
                    (shown, block.strip()[-200:])))

    sweats = [lib['listing']('p-e00001', 'Sweatshirts', 3199, {'size': 'Small, Large', 'sleeve length': 'long'}),
              lib['listing']('p-e00002', 'Sweatshirts', 900, {'size': 'Small, Medium, Large', 'fit': 'classic'}),
              lib['listing']('p-e00003', 'Sweatshirts', 2500, {'size': 'Large', 'sleeve length': 'long'})]
    ep, _ = lib['episode'](m, client, listings=sweats, items=[('sweatshirt', 'Sweatshirts', 1, ['size: large', 'sleeve length: not short'])], budget=5000, pick='cheapest', cart=[('p-e00001', 1)])
    _, prompt = ep.check_prompt(False, ['p-e00001'])
    block = prompt.split('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[-1] if 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT' in prompt else ''
    results.append(('"not short" on a shelf that states sleeve length: a cheaper listing silent on it is not shown; a cheaper one stating it is', 'p-e00002' not in block and 'p-e00003' in block, block.strip()[-200:]))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:200])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
