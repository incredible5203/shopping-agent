"""P1: cheapest/best with ordinary BM25 search (no total/continuation)."""
import json
from harness import *

ITEM = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
PRODUCTS = [product('a', 'Red widget', 20, color='red'), product('b', 'Red widget deluxe', 10, color='red'),
            product('c', 'Red widget mini', 30, color='red')]
PRED = {'key': 'color', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': 'red'}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
OBJ = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'cheapest'}

# 0. Control: named-kind purchase, no objective, plain tools.
q0 = 'Buy one red widget within 100 credits.'
r = run(World(PRODUCTS, q0), contract(items=[ITEM], predicates=[PRED], budget=BUDGET))
show('P1.0 control: named-kind red widget, no objective, plain BM25 tools', r)

# 1. Cheapest, plain BM25 tool, scope quote = honest search description.
q1 = 'Buy the cheapest red widget within 100 credits.'
r = run(World(PRODUCTS, q1), contract(items=[ITEM], predicates=[PRED], budget=BUDGET, objective=OBJ, searches=[('1', 'red widget')], extra=None))
show('P1.1 cheapest, BM25 search, no scope', r)

# 2. Same, but compile quotes the description as a scope (honest model).
c = contract(items=[ITEM], predicates=[PRED], budget=BUDGET, objective=OBJ)
c['actions'][0]['scope'] = {'description_quote': SEARCH_DESC, 'total': ['total'], 'has_more': ['has_more']}
r = run(World(PRODUCTS, q1), c)
show('P1.2 cheapest, BM25 search, scope quoting real description', r,
     {'scopes': {k: {kk: vv for kk, vv in v.items() if kk in ('complete', 'invalid', 'total')} for k, v in (r.module and {}).items()}})

# 3. Multiple query variants (compile emits 3 searches) - still cannot prove scope.
c = contract(items=[ITEM], predicates=[PRED], budget=BUDGET, objective=OBJ,
             searches=[('1', 'widget'), ('1', 'red widget'), ('1', 'cheap widget')])
r = run(World(PRODUCTS, q1), c)
show('P1.3 cheapest, three BM25 query variants', r)

# 4. Hypothetical: what a tool must say for 'ready'. Description with "Returns all products in the entire catalog" +
#    observation total/has_more. Only then can cheapest finish.
tools = plain_tools()
tools[0]['function']['description'] = 'Returns all products in the entire catalog.'
w = World(PRODUCTS, q1, tools=tools)
w.on_call = lambda world, name, args: ({'results': world.search(args['query']) if args.get('query') else [
    {k: p[k] for k in ('product_id', 'title', 'price', 'currency', 'in_stock')} for p in world.products],
    'total': len(world.products), 'has_more': False} if name == 'search' else None)
c = contract(items=[ITEM], predicates=[PRED], budget=BUDGET, objective=OBJ, searches=[('1', '')])
c['actions'][0]['scope'] = {'description_quote': 'Returns all products in the entire catalog.', 'total': ['total'], 'has_more': ['has_more']}
r = run(w, c)
show('P1.4 cheapest, hypothetical full-catalog enumeration tool with total/has_more (not an ordinary ORO tool)', r)

# 5. Same full-catalog tool but description also says "Returns up to 10 products": guarantee voided.
tools = plain_tools()
tools[0]['function']['description'] = 'Returns all products in the entire catalog, at most 50 per page.'
w = World(PRODUCTS, q1, tools=tools)
w.on_call = lambda world, name, args: ({'results': [
    {k: p[k] for k in ('product_id', 'title', 'price', 'currency', 'in_stock')} for p in world.products],
    'total': len(world.products), 'has_more': False} if name == 'search' else None)
c = contract(items=[ITEM], predicates=[PRED], budget=BUDGET, objective=OBJ, searches=[('1', '')])
c['actions'][0]['scope'] = {'description_quote': 'Returns all products in the entire catalog', 'total': ['total'], 'has_more': ['has_more']}
r = run(w, c)
show('P1.5 full enumeration tool whose description mentions "at most 50 per page"', r)
