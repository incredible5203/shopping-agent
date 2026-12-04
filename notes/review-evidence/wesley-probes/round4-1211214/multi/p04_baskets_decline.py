"""P4 + P6: multi-item baskets with plain tools; decline-shaped tasks with plain tools; 4,096 bound."""
from harness import *

BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
ITEMS = [{'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False},
         {'key': '2', 'kind': 'gadget', 'quote': 'gadget', 'quantity': 1, 'generic': False}]

widgets = [product(f'w{i}', f'Widget {i}', 20 + i, seller='S' if i % 2 else 'T') for i in range(10)]
gadgets = [product(f'g{i}', f'Gadget {i}', 30 + i, seller='S' if i % 2 else 'T') for i in range(10)]

# 4.1 two-item basket, no objective, plain tools
q = 'Buy one widget and one gadget within 100 credits.'
r = run(World(widgets + gadgets, q), contract(items=ITEMS, budget=BUDGET, searches=[('1', 'widget'), ('2', 'gadget')]))
show('P4.1 two items, no objective, plain BM25', r)

# 4.2 two-item cheapest basket (joint total), plain tools
q = 'Buy one widget and one gadget, cheapest total, within 100 credits.'
obj = {'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'cheapest total'}
r = run(World(widgets + gadgets, q), contract(items=ITEMS, budget=BUDGET, objective=obj, searches=[('1', 'widget'), ('2', 'gadget')]))
show('P4.2 two items, cheapest joint total, plain BM25', r)

# 4.3 two items, same seller
q = 'Buy one widget and one gadget from the same seller within 100 credits.'
r = run(World(widgets + gadgets, q), contract(items=ITEMS, budget=BUDGET, same_seller={'value': True, 'quote': 'same seller'},
                                               searches=[('1', 'widget'), ('2', 'gadget')]))
show('P4.3 two items, same seller, plain BM25', r)

# 4.4 three items, 10 hits each, no objective: unopened hits populate every item's domain
ITEMS3 = ITEMS + [{'key': '3', 'kind': 'doohickey', 'quote': 'doohickey', 'quantity': 1, 'generic': False}]
dooh = [product(f'd{i}', f'Doohickey {i}', 10 + i) for i in range(10)]
q = 'Buy one widget, one gadget and one doohickey within 100 credits.'
r = run(World(widgets + gadgets + dooh, q, max_steps=40), contract(items=ITEMS3, budget=BUDGET,
                                                                  searches=[('1', 'widget'), ('2', 'gadget'), ('3', 'doohickey')]))
show('P4.4 three items, 10 BM25 hits each, no objective, max_steps=40', r)

# 4.5 direct check of the 4,096 bound with unopened summaries (table-level)
m = load()
import copy
from harness import plain_tools
c = contract(items=ITEMS3, budget=None, searches=[('1', 'widget'), ('2', 'gadget'), ('3', 'doohickey')])
t = m.CandidateTable(q, plain_tools(), c)
for a in [x for x in t.actions if x['role'] == 'search']:
    t.ingest(a, {'results': [{'product_id': p['product_id'], 'title': p['title'], 'price': p['price'], 'currency': 'credits', 'in_stock': True}
                              for p in widgets + gadgets + dooh][:30]})
res = t.best_basket()
print('=' * 100)
print('P4.5 table: 30 unopened summaries, 3 items, no budget ->', res['status'], res['reason'], res.get('search'))

# 6.1 decline-shaped: every widget over budget (plain tools)
q = 'Buy one widget within 100 credits. If nothing fits, decline.'
over = [product(f'w{i}', f'Widget {i}', 150 + i) for i in range(5)]
r = run(World(over, q), contract(items=[ITEMS[0]], budget=BUDGET))
show('P6.1 decline-shaped: all widgets over budget (plain BM25)', r)

# 6.2 decline-shaped: only accessories found
acc = [product(f'w{i}', f'Widget carrying case {i}', 15) for i in range(5)]
r = run(World(acc, 'Buy one widget within 100 credits.'), contract(items=[ITEMS[0]], budget=BUDGET))
show('P6.2 decline-shaped: only widget cases exist (plain BM25)', r)

# 6.3 decline-shaped: search returns nothing at all
r = run(World([product('x', 'Gizmo', 10)], 'Buy one widget within 100 credits.'), contract(items=[ITEMS[0]], budget=BUDGET))
show('P6.3 decline-shaped: zero search hits (plain BM25)', r)
