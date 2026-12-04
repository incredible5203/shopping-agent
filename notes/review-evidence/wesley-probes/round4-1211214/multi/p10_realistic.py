"""P10: ORO-shaped world (search -> product_id+sku hits, view -> facts + variants, order needs product_id+sku);
top-k truncation without query reformulation."""
import copy, json
from harness import *

VARIANT_PRODUCTS = [
    {'product_id': '101', 'title': 'Acme Red Widget', 'brand': 'Acme', 'facts': {'color': 'red', 'size': 'M'},
     'variants': [{'sku': '101-1', 'price': 30.0, 'currency': 'PHP', 'in_stock': True, 'options': 'M'},
                  {'sku': '101-2', 'price': 32.0, 'currency': 'PHP', 'in_stock': False, 'options': 'L'}]},
    {'product_id': '102', 'title': 'Bolt Blue Widget', 'brand': 'Bolt', 'facts': {'color': 'blue', 'size': 'L'},
     'variants': [{'sku': '102-1', 'price': 25.0, 'currency': 'PHP', 'in_stock': True, 'options': 'L'}]},
]
tools = [
    tool('search', 'Full-text search the catalog. Returns up to 10 products.', {'query': {'type': 'string'}, 'in_stock': {'type': 'boolean'}, 'k': {'type': 'integer'}}, ['query']),
    tool('view', 'View one product, raw product facts, and its variants (sku, current price, current stock).', {'product_id': {'type': 'string'}}, ['product_id']),
    tool('message', 'Send a short message to the shopper.', {'content': {'type': 'string'}}, ['content']),
    tool('place_order', 'Place the order for a variant. Ends the session.', {'product_id': {'type': 'string'}, 'sku': {'type': 'string'}}, ['product_id', 'sku']),
    tool('decline', 'Decline the request when nothing fits. Ends the session.', {'reason': {'type': 'string'}}, []),
]


def world(query, max_steps=20):
    w = World([], query, tools=tools, max_steps=max_steps)
    def hook(world, name, args):
        if name == 'search':
            hits = []
            for p in VARIANT_PRODUCTS:
                for v in p['variants']:
                    if any(word in p['title'].casefold() for word in args['query'].casefold().split()):
                        hits.append({'product_id': p['product_id'], 'sku': v['sku'], 'title': p['title'], 'brand': p['brand'],
                                     'price': v['price'], 'currency': v['currency'], 'in_stock': v['in_stock']})
            return {'action': 'search', 'results': hits[:10]}
        if name == 'view':
            p = next((p for p in VARIANT_PRODUCTS if p['product_id'] == args['product_id']), None)
            return copy.deepcopy(p) if p else {'error': 'unknown product'}
        if name == 'place_order':
            world.finished = True
            return {'ordered': args}
        return None
    w.on_call = hook
    return w


def relate(context, w):
    obs = context['observation']
    if not isinstance(obs, dict) or 'product_id' not in obs:
        return {'meanings': [], 'values': [], 'bindings': []}
    src = str(context['source'])
    meanings = [{'item': '1', 'id': obs['product_id'], 'sku': v['sku'], 'member': 'widget' in obs['title'].casefold(), 'source': src, 'quote': obs['title']}
                for v in obs.get('variants', [])]
    values = [{'item': '1', 'id': obs['product_id'], 'sku': v['sku'], 'field': 'color', 'actual': obs['facts']['color'], 'expected': 'red',
               'relation': 'equal' if obs['facts']['color'] == 'red' else 'different', 'source': src, 'quote': obs['facts']['color']}
              for v in obs.get('variants', [])]
    return {'meanings': meanings, 'values': values, 'bindings': []}


c = {'complete': True, 'unresolved': [],
     'items': [{'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}],
     'predicates': [{'key': 'color', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': 'red'}],
     'budget': {'value': 100, 'unit': 'PHP', 'quote': '100 PHP'}, 'same_seller': None, 'question_limit': None,
     'objective': {'mode': 'none', 'scope': 'item', 'criteria': []}, 'duties': [], 'requires_quote': False,
     'actions': [
         {'role': 'search', 'tool': 'search', 'args': {'query': 'red widget'}, 'item': '1',
          'records': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock']}},
         {'role': 'detail', 'tool': 'view', 'args': {}, 'slots': {'id': ['product_id']},
          'records': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'],
                      'variants': {'rows': ['variants'], 'sku': ['sku'], 'price': ['price'], 'stock': ['in_stock'], 'unit': ['currency']}}},
         {'role': 'message', 'tool': 'message', 'args': {}, 'slots': {'message': ['content']}},
         {'role': 'purchase', 'tool': 'place_order', 'args': {}, 'slots': {'id': ['product_id'], 'sku': ['sku']}},
         {'role': 'decline', 'tool': 'decline', 'args': {'reason': 'Nothing fits.'}, 'slots': {}}]}
r = run(world('Buy one red widget within 100 PHP.'), c, relate=relate)
show('P10.1 ORO-shaped variant world, named kind, no approval', r)

# P10.2 top-k truncation: 12 widget accessories outrank the one real widget; compile query is fixed
acc = [product(f'x{i}', f'Widget widget case {i}', 5) for i in range(12)]
real = [product('w', 'Widget', 40)]
r = run(World(acc + real, 'Buy one widget within 100 credits.'),
        contract(items=[{'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}],
                 budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}))
show('P10.2 real widget ranked 13th behind accessories; k=10; no reformulation', r)
