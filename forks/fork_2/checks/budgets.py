"""Offline cases for per-item budgets: the brief's items carry their own limits, and the whole-order budget is kept
only when it is a limit of its own.

Each case gives a brief (as the model would return it) and listings. The agent's own brief reading
(`items_of_brief`, `merge_twins`, `read_budget`) runs, then its finish. A case passes when the agent buys the expected
lines (or declines when it should). Offline: no model, no network.

Usage: python3 -I checks/budgets.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

SHIRTS = [('p-s00001', 'Shirts', 324, {'fabric': 'polyester', 'color': 'white'}),
          ('p-s00002', 'Shirts', 900, {'fabric': 'polyester', 'color': 'blue'})]
BOOTS = [('p-b00001', 'Winter Boots', 572, {'pattern': 'embroidery', 'material': 'suede'}),
         ('p-b00002', 'Winter Boots', 214, {'pattern': 'plain', 'material': 'suede'}),
         ('p-b00003', 'Winter Boots', 250, {'pattern': 'embroidery', 'material': 'leather'})]
ITEMS = [{'name': 'shirt', 'shelf': 'Shirts', 'quantity': 1, 'musts': ['fabric: polyester']},
         {'name': 'winter boots', 'shelf': 'Winter Boots', 'quantity': 1, 'musts': ['pattern: embroidery', 'material: not leather']}]


def items_with(budgets):
    return [dict(item, budget=b) for item, b in zip(ITEMS, budgets)]


CASES = [
    ('per-item limits, and the total read as one item\'s limit', {'items': items_with([405, 715]), 'budget': 715, 'budget_scope': 'total'}, ['p-b00001', 'p-s00001']),
    ('per-item limits, no total', {'items': items_with([405, 715]), 'budget': None, 'budget_scope': None}, ['p-b00001', 'p-s00001']),
    ('per-item limits and a real whole-order limit that rules the pair out', {'items': items_with([405, 715]), 'budget': 800, 'budget_scope': 'total'}, 'declined'),
    ('one whole-order limit only (unchanged behaviour)', {'items': items_with([None, None]), 'budget': 1000, 'budget_scope': 'total'}, ['p-b00001', 'p-s00001']),
    ('one whole-order limit only, too small for any pair', {'items': items_with([None, None]), 'budget': 700, 'budget_scope': 'total'}, 'declined'),
    ('an item limit too small for its only fitting listing', {'items': items_with([405, 500]), 'budget': None, 'budget_scope': None}, 'declined'),
    ('a single item whose limit sits on the item', {'items': [dict(ITEMS[0], budget=400)], 'budget': None, 'budget_scope': None}, ['p-s00001']),
]


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    ok = 0
    for name, brief, want in CASES:
        listings = [lib['listing'](i, shelf, price, facts) for i, shelf, price, facts in SHIRTS + BOOTS]
        ep, store = lib['episode'](m, client, listings=listings, items=[('placeholder', 'Shirts', 1, [])])
        ep.items = []
        ep.brief.update({'budget_unit': 'US cents', 'pick': 'cheapest'}, **{k: v for k, v in brief.items() if k != 'items'})
        ep.budget = None
        ep.items_of_brief(brief)
        ep.merge_twins()
        ep.read_budget(ep.brief)
        try:
            ep.finish(again=True)
            if not ep.finished:
                ep.finish()
            error = None
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'[:200]
        ended = store.ended[0] if store.ended else 'not ended'
        got = sorted(i for i, n in store.ended[1].items() if n > 0) if ended == 'bought' else ended
        good = got == want and error is None
        ok += good
        print('ok ' if good else 'BAD', name, '| want', want, '| got', got, '| budget', ep.budget, '| musts', [i.musts for i in ep.items], error or '')
    print('passed', ok, 'of', len(CASES))


if __name__ == '__main__':
    main()
