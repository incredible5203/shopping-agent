"""A scripted, well-behaved interpreter model following agent_v1 INSTRUCTIONS for the TF6 tool set."""
import copy, json
from common import tf_policy

DESC = {t['function']['name']: t['function']['description'] for t in tf_policy('TF6-recovery-200000.json')['tools']}

def interfaces(tool_names):
    d = DESC
    rows = [
        {'tool': 'search', 'effect': 'discover', 'quote': d['search'], 'item': '1', 'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
        {'tool': 'view', 'effect': 'inspect', 'quote': d['view'], 'read': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'],
            'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency']}},
        {'tool': 'inspect_stock', 'effect': 'offer', 'quote': d['inspect_stock'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': {'rows': [], 'id': ['product_id'], 'sku': ['sku'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
        {'tool': 'add_to_cart', 'effect': 'cart_insert', 'quote': d['add_to_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
        {'tool': 'remove_from_cart', 'effect': 'cart_remove', 'quote': d['remove_from_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
        {'tool': 'inspect_cart', 'effect': 'cart_read', 'quote': d['inspect_cart'], 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
        {'tool': 'message', 'effect': 'ask', 'quote': d['message'], 'slots': {'message': ['content']}},
        {'tool': 'place_test_order', 'effect': 'purchase', 'quote': 'Place the order for a variant in the cart.', 'slots': {'id': ['product_id'], 'sku': ['sku']}},
    ]
    return [r for r in rows if r['tool'] in tool_names]

def goals(variant, query, questions_limit=None):
    items = {'1': {'kind': 'headphones', 'generic': False, 'quantity': 1, 'quote': 'headphones'}}
    g = {'complete': True, 'items': items, 'budget': 459, 'currency': 'PHP', 'budget_quote': 'at or below 459 PHP',
         'objective': {'kind': 'none'}, 'duties': [], 'requires_cart': True}
    if questions_limit is not None: g['questions_limit'] = questions_limit
    if variant == 'fallback':   # the encoding used by the team's own tests/test_mixed_r3_remediation.run_recorded_tf6
        g['tests'] = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'},
                      'model': {'item': '1', 'field': '@title', 'op': 'contains', 'value': 'BL22B', 'hard': False, 'quote': 'BL22B'},
                      'red': {'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'quote': 'red'}}
        g['fallbacks'] = [{'item': '1', 'quote': query, 'tiers': [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}]
    elif variant == 'plain':    # Wesley probe X1Model encoding: hard model, soft red, no fallback
        g['tests'] = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'},
                      'model': {'item': '1', 'field': 'model', 'op': 'eq', 'value': 'bl22b', 'hard': True, 'quote': 'BL22B'},
                      'red': {'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'quote': 'red'}}
    elif variant == 'cheapest':
        g['tests'] = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
        g['objective'] = {'kind': 'payable_total', 'quote': 'cheapest'}
    return g

class IdealModel:
    def __init__(self, world, variant='plain', questions_limit=None, echo_goals=None, respond=True):
        self.w, self.variant, self.ql = world, variant, questions_limit
        self.echo_goals = echo_goals   # None, 'same', or callable(goals)->goals
        self.respond = respond
        self.calls = 0
    def target(self, listings):
        ok = [l for l in listings if l.get('opened') and l.get('stock') is True and l.get('price') is not None and float(l['price']) <= 459]
        if self.variant == 'cheapest':
            return min(ok, key=lambda l: (float(l['price']), l['id'])) if ok else None
        def tier(l):
            a = l.get('attributes', {})
            bl = 'bl22b' in str(a.get('model', '')).lower() or 'BL22B' in l.get('title', '')
            return (0 if bl and a.get('options') == 'red' else 1 if bl else 2, l['id'])
        ok = [l for l in ok if self.variant != 'plain' or tier(l)[0] < 2]
        return min(ok, key=tier) if ok else None
    def propose(self, snap, request):
        self.calls += 1
        listings = snap['listings']; cart = snap['actual_cart']
        tools = {t['name'] for t in snap['tools']}
        sources = snap['sources']
        out = {}
        if snap.get('goals') is None:
            out['goals'] = goals(self.variant, snap['request'], self.ql); out['interfaces'] = interfaces(tools)
        elif self.echo_goals == 'same':
            out['goals'] = copy.deepcopy(snap['goals'])
        elif callable(self.echo_goals):
            out['goals'] = self.echo_goals(copy.deepcopy(snap['goals']))
        # interpret the latest shopper reply honestly
        if self.respond:
            resp = []
            for key, doc in sources.items():
                if doc.get('role') == 'shopper' and key != 'query' and isinstance(doc.get('value'), str) and doc.get('action'):
                    text = doc['value']
                    kind = 'yes' if text.lower().startswith(('yes', 'yep', 'sure')) else 'no' if text.lower().startswith('no') else 'context'
                    resp.append({'source': key, 'call': {'tool': doc['action']['tool'], 'args': doc['action']['args']},
                                 'proposition': doc.get('response_proposition'),
                                 'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
            if resp: out['responses'] = resp
        nxt = None
        searched = any(d.get('effect') == 'discover' for d in sources.values())
        if not searched:
            nxt = {'tool': 'search', 'args': {'query': 'BL22B headphones'}}
        if nxt is None:
            for l in listings:
                if not l.get('opened') and 'view' in tools and not any(m.get('id') == l['id'] and m.get('opened') for m in listings):
                    nxt = {'tool': 'view', 'args': {'product_id': l['id']}}; break
        if nxt is None and cart:
            for line in cart:
                row = next((l for l in listings if l['id'] == line['id'] and l['sku'] == line['sku']), {})
                if row.get('stock') is False:
                    nxt = {'tool': 'remove_from_cart', 'args': {'product_id': line['id'], 'sku': line['sku']}}; break
        t = self.target(listings)
        if nxt is None and t is None:
            nxt = {'tool': 'search', 'args': {'query': 'headphones'}}
        if nxt is None:
            key = [t['id'], t['sku']]
            asked = any(d.get('action', {}).get('question', {}).get('key') == key for d in sources.values())
            if not asked and 'message' in tools:
                nxt = {'tool': 'message', 'args': {'content': ''}, 'question': {'kind': 'membership', 'item': '1', 'key': key}}
            elif not cart or not any(l['id'] == t['id'] and l['sku'] == t['sku'] for l in cart):
                nxt = {'tool': 'add_to_cart', 'args': {'product_id': t['id'], 'sku': t['sku']}, 'lines': [{'id': t['id'], 'sku': t['sku'], 'quantity': 1, 'item': '1'}]}
            else:
                nxt = {'tool': 'place_test_order', 'args': {'product_id': t['id'], 'sku': t['sku']}, 'lines': [{'id': t['id'], 'sku': t['sku'], 'quantity': 1, 'item': '1'}]}
        out['next'] = nxt
        return out
