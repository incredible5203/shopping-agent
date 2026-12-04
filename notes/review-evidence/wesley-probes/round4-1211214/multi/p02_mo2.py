"""P2: MO2 competitive pruning (needs an enumeration world, since BM25 can never reach 'ready')."""
import copy
from harness import *

ENUM_DESC = 'Returns all products in the entire catalog.'


def enum_world(products, query, *, shopper=None, extra_tools=(), max_steps=30):
    tools = plain_tools(extra=extra_tools)
    tools[0]['function']['description'] = ENUM_DESC
    w = World(products, query, tools=tools, shopper=shopper, max_steps=max_steps)
    def hook(world, name, args):
        if name == 'search':
            return {'results': [{k: p[k] for k in ('product_id', 'title', 'price', 'currency', 'in_stock')} for p in world.products],
                    'total': len(world.products), 'has_more': False}
        return None
    w.on_call = hook
    return w


def enum_contract(objective, *, quantity=1, extra_actions=(), **kw):
    c = contract(items=[{'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': quantity, 'generic': False}],
                 budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=objective, searches=[('1', '')], **kw)
    c['actions'][0]['scope'] = {'description_quote': ENUM_DESC, 'total': ['total'], 'has_more': ['has_more']}
    c['actions'] += list(extra_actions)
    return c


def relate_unknown_for(ids):
    """Model cannot tell membership for these listings (omits the meaning)."""
    def relate(context, world):
        obs = context.get('observation', {})
        if not isinstance(obs, dict) or 'product_id' not in obs:
            return {'meanings': [], 'values': [], 'bindings': []}
        if obs['product_id'] in ids:
            return {'meanings': [], 'values': [], 'bindings': []}
        return {'meanings': [{'item': '1', 'id': obs['product_id'], 'sku': '', 'member': True, 'source': str(context['source']), 'quote': obs['title']}],
                'values': [], 'bindings': []}
    return relate


PRICE = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'cheapest'}
Q = 'Buy the cheapest widget within 100 credits.'

cases = {
    'a) worse rivals b=30,c=40 unknown membership': [product('a', 'Widget A', 20), product('b', 'Gizmo B', 30), product('c', 'Gizmo C', 40)],
    'b) better rival b=10 unknown membership': [product('a', 'Widget A', 20), product('b', 'Gizmo B', 10)],
    'c) exact tie b=20 unknown membership': [product('a', 'Widget A', 20), product('b', 'Gizmo B', 20)],
    'e) unknown-price rival': [product('a', 'Widget A', 20), product('b', 'Gizmo B', None)],
}
for title, products in cases.items():
    r = run(enum_world(products, Q), enum_contract(PRICE), relate=relate_unknown_for({'b', 'c'}))
    show('P2.' + title, r)

# d) tie-breaker: price then rating(max). b ties on price but has a better rating with unknown membership.
LEX2 = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}, {'field': 'rating', 'direction': 'max'}], 'quote': 'cheapest'}
products = [product('a', 'Widget A', 20, rating=4), product('b', 'Gizmo B', 20, rating=5)]
r = run(enum_world(products, 'Buy the cheapest widget within 100 credits, then best rated.'), enum_contract(LEX2), relate=relate_unknown_for({'b'}))
show('P2.d) tie on price, better rating tie-breaker, unknown membership', r)

# f) unit price vs payable total: quote tool with charges. a unit 20 + 40 shipping, b unit 30 + 0.
QUOTE_DESC = 'Return the final payable total including all charges for the exact lines.'
LINE = {'type': 'object', 'properties': {'id': {'type': 'string'}, 'quantity': {'type': 'integer'}}, 'required': ['id', 'quantity'], 'additionalProperties': False}
quote_tool = tool('quote', QUOTE_DESC, {'lines': {'type': 'array', 'items': LINE}}, ['lines'])
SHIP = {'a': 40, 'b': 0}
products = [product('a', 'Widget A', 20), product('b', 'Widget B', 30)]
w = enum_world(products, 'Buy the widget with the lowest final total within 100 credits.', extra_tools=[quote_tool])
base_hook = w.on_call
def hook(world, name, args):
    if name == 'quote':
        lines = args['lines']
        sub = sum(next(p['price'] for p in world.products if p['product_id'] == l['id']) * l['quantity'] for l in lines)
        ship = sum(SHIP[l['id']] for l in lines)
        return {'lines': [{'id': l['id'], 'sku': '', 'quantity': l['quantity']} for l in lines], 'total': sub + ship, 'currency': 'credits',
                'charges': [{'amount': ship, 'unit': 'credits'}], 'complete': True}
    return base_hook(world, name, args)
w.on_call = hook
quote_action = {'role': 'quote', 'tool': 'quote', 'args': {}, 'slots': {'lines': ['lines']},
                'payable': {'description_quote': QUOTE_DESC, 'lines': ['lines'], 'id': ['id'], 'sku': ['sku'], 'quantity': ['quantity'],
                            'total': ['total'], 'unit': ['currency'], 'charges': ['charges'], 'complete': ['complete']}}
TOTAL = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'lowest final total'}
c = enum_contract(TOTAL, extra_actions=[quote_action])
c['requires_quote'] = True
r = run(w, c)
show('P2.f) @payable_total objective: a 20+40 ship vs b 30+0', r)
