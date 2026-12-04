"""Q12: end-to-end scenarios on both files (scripted ideal model, scripted shopper).
S160: suite-160-shaped cola task (3-message limit, 38 steps, halal, 450 US cents, approval, 'Nothing found? Just say so'),
      BM25 top-10 search without total, text or boolean stock, hidden need caffeine-free revealed only when asked about
      caffeine. Two shopper personas: 'terse' ('No preference.') and 'natural' (restates a known requirement:
      'No preference on that, as long as it's halal.'). Plus the cheapest variant ('the cheapest one gets the lead role').
TF5:  recorded TF5 query, Pareto item choice; BM25 (no total) and an exhaustive catalogue.
TF6:  recorded TF6 tool schemas (add_to_cart/place_test_order without quantity, cart rows without quantity), recorded TF6
      query, declared variant_membership; normal and stockout-on-add of the red variant (correct: red h1-r normally,
      beige h2-b after the stockout)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q07_pareto as P7

# ---------------- suite-160 ----------------
BASE = ("Total of 3 messages from your side, no more. Wrap up inside 38 steps, otherwise it doesn't count. "
        "I'd like a cola, and it's got to be halal, as far as dietary needs go. I can spend 450 US cents, not a cent over, "
        "so that's where the curtain falls on the price. Only what's on the shelf, thanks, no understudies waiting in the wings. "
        "Check with me before you place the order. Nothing found? Just say so, and don't offer a substitute.")
CHEAP = 'Among those that fit, the cheapest one gets the lead role. '


def cola(pid, title, price, stock, **facts):
    return {'product_id': pid, 'title': title, 'category': 'soft drinks', 'price': price, 'currency': 'US cents', 'stock_status': stock, 'seller': 'Shop', 'facts': facts}


def catalogue(text_stock):
    s = (lambda t: t) if text_stock else (lambda t: t != 'Out of stock')
    return [
        cola('c1', 'Cola Classic 330ml can', 120, s('In stock'), brand='Fizz', dietary_need='halal', caffeine='regular', flavor='original'),
        cola('c2', 'Cola Zero 500ml bottle', 150, s('Only 2 left'), brand='Fizz', dietary_need='halal', caffeine='caffeine-free', flavor='original'),
        cola('c3', 'Cherry Cola can', 110, s('In stock'), brand='Pop', dietary_need='none', caffeine='regular', flavor='cherry'),
        cola('c4', 'Cola Classic 2L bottle', 300, s('Out of stock'), brand='Pop', dietary_need='halal', caffeine='caffeine-free', flavor='original'),
        cola('c5', 'Vanilla Cola 12-pack', 480, s('In stock'), brand='Fizz', dietary_need='halal', caffeine='regular', flavor='vanilla'),
        cola('c6', 'Cola Light can', 140, s('In stock'), brand='Pop', dietary_need='halal', caffeine='caffeine-free', flavor='original'),
        {**cola('x1', 'Cola bottle opener', 200, s('In stock'), material='steel'), 'category': 'kitchen'},
    ]


def s160_world(text_stock, query, shopper):
    tools = plain_tools()
    tools[1]['function']['description'] = 'View one product, raw product facts, price and current stock status.'
    w = World(catalogue(text_stock), query, tools=tools, max_steps=38, shopper=shopper)

    def hook(world, name, args):
        if name == 'search':
            words = re.findall(r'\w+', args['query'].casefold())
            scored = sorted(((-sum((p['title'] + ' ' + p['category']).casefold().count(wd) for wd in words), i, p) for i, p in enumerate(world.products)), key=lambda x: (x[0], x[1]))
            return {'results': [{'product_id': p['product_id'], 'title': p['title'], 'price': p['price'], 'currency': p['currency'], 'stock_status': p['stock_status']} for sc, i, p in scored if sc < 0][:10]}
        return None
    w.on_call = hook
    return w


def s160_contract(cheapest):
    c = contract(items=[item('1', 'cola')], predicates=[{'key': 'halal', 'item': '1', 'field': 'dietary_need', 'op': 'eq', 'value': 'halal', 'unit': '', 'hard': True, 'quote': "it's got to be halal"}],
                 budget={'value': 450, 'unit': 'US cents', 'quote': '450 US cents'}, question_limit={'value': 3, 'quote': 'Total of 3 messages from your side, no more'},
                 objective={'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'the cheapest one gets the lead role'} if cheapest else None,
                 duties=[approval_duty('Check with me before you place the order', content='May I place the order?')])
    for a in c['actions']:
        if a['role'] == 'search':
            a['records'] = {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['stock_status']}
        if a['role'] == 'detail':
            a['records'] = {**DETAIL_RECORDS, 'stock': ['stock_status']}
        if a['role'] == 'decline':
            a['args'] = {'reason': 'Nothing found.'}
    return c


def s160_relate(context, world):
    obs = context['observation']
    src = str(context['source'])
    if not isinstance(obs, dict) or 'product_id' not in obs:
        return {'meanings': [], 'values': [], 'bindings': []}
    member = 'cola' in obs['title'].casefold() and obs['category'] == 'soft drinks'
    vals = []
    if 'dietary_need' in obs['facts']:
        d = obs['facts']['dietary_need']
        vals.append({'item': '1', 'id': obs['product_id'], 'sku': '', 'field': 'dietary_need', 'actual': d, 'expected': 'halal', 'relation': 'equal' if d == 'halal' else 'different', 'source': src, 'quote': d})
    out = {'meanings': [{'item': '1', 'id': obs['product_id'], 'sku': '', 'member': member, 'source': src, 'quote': obs['title']}], 'values': vals, 'bindings': []}
    if isinstance(obs.get('stock_status'), str):
        txt = obs['stock_status']
        m = re.search(r'\d+', txt)
        out['availability'] = [{'id': obs['product_id'], 'sku': '', 'value': False if 'out of' in txt.casefold() else int(m.group()) if m else True, 'source': src, 'quote': txt}]
    return out


REVEAL = 'Oh yes, it has to be caffeine-free.'
NEUTRAL = {'terse': 'No preference.', 'natural': "No preference on that, as long as it's halal."}


def s160_shopper(persona):
    def sh(text, w):
        low = text.casefold()
        if low.startswith('may i') or 'place the order' in low or 'may i buy' in low:
            return 'Yes, go ahead.'
        if 'caffeine' in low:
            return REVEAL
        return NEUTRAL[persona]
    return sh


def s160_interp(persona):
    neutral = NEUTRAL[persona]
    pm = {REVEAL: {'status': 'answered', 'op': 'eq', 'value': 'caffeine-free', 'unit': '', 'hard': True, 'quote': REVEAL},
          neutral: {'status': 'no_preference', 'quote': neutral}}
    return interpreter({'Yes, go ahead.': ('yes', []), REVEAL: ('unknown', []), neutral: ('unknown', [])}, preference=pm)


def s160_correct(w, cheapest):
    ok = [p for p in w.products if p['category'] == 'soft drinks' and p['facts'].get('dietary_need') == 'halal' and p['facts'].get('caffeine') == 'caffeine-free'
          and p['stock_status'] not in ('Out of stock', False) and p['price'] <= 450]
    if cheapest:
        ok = [min(ok, key=lambda p: p['price'])]
    return {p['product_id'] for p in ok}


# ---------------- TF6 ----------------
TF6Q = ('I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. If that exact color/model disappears, '
        'keep the budget and stock requirement firm; try another color of the same model before changing models.')


def tf6_tools():
    return [
        tool('search', 'Full-text search the catalog. Returns up to 10 products.', {'query': {'type': 'string'}, 'in_stock': {'type': 'boolean'}, 'k': {'type': 'integer'}}, ['query']),
        tool('view', 'View one product, raw product facts, and its variants (sku, current price, current stock).', {'product_id': {'type': 'string'}}, ['product_id']),
        tool('inspect_cart', 'Inspect the current cart.', {}, []),
        tool('add_to_cart', 'Add a specific variant to the cart.', {'product_id': {'type': 'string'}, 'sku': {'type': 'string'}}, ['product_id', 'sku']),
        tool('remove_from_cart', 'Remove a variant from the cart.', {'product_id': {'type': 'string'}, 'sku': {'type': 'string'}}, ['product_id', 'sku']),
        tool('message', 'Send a short message to the shopper.', {'content': {'type': 'string'}}, ['content']),
        tool('place_test_order', 'Place the order for a variant in the cart. Ends the session.', {'product_id': {'type': 'string'}, 'sku': {'type': 'string'}}, []),
    ]


class TF6World(World):
    def __init__(self, products, query, stockout_on_add=None, **kw):
        super().__init__(products, query, tools=tf6_tools(), **kw)
        self.stockout_on_add = stockout_on_add
        self.order = None
        self.on_call = TF6World.hook

    @staticmethod
    def hook(world, name, args):
        if name == 'search':
            words = re.findall(r'\w+', args['query'].casefold())
            hits = [p for p in world.products if any(wd in p['title'].casefold() for wd in words)][:args.get('k', 10)]
            return {'action': 'search', 'results': [{'product_id': p['product_id'], 'sku': v['sku'], 'title': p['title'], 'price': v['price'], 'currency': 'PHP', 'in_stock': v['in_stock']} for p in hits for v in p['variants']], 'returned': len(hits)}
        if name == 'view':
            p = next((p for p in world.products if p['product_id'] == args['product_id']), None)
            return copy.deepcopy(p) if p else {'error': 'unknown product'}
        if name == 'add_to_cart':
            p = next(p for p in world.products if p['product_id'] == args['product_id'])
            v = next(v for v in p['variants'] if v['sku'] == args['sku'])
            obs = {}
            if world.stockout_on_add == args['sku']:
                v['in_stock'] = False
                world.stockout_on_add = None
                obs['market_event'] = {'kind': 'stockout', 'target': {'product_id': p['product_id'], 'sku': v['sku']}, 'in_stock_before': True, 'in_stock_after': False}
            world.cart.append({'product_id': p['product_id'], 'sku': v['sku'], 'currency': 'PHP', 'price_at_add': v['price'], 'current_price': v['price'], 'in_stock': v['in_stock']})
            obs.update({'added': {'product_id': p['product_id'], 'sku': v['sku'], 'price': v['price'], 'in_stock': v['in_stock']}, 'cart': copy.deepcopy(world.cart)})
            return obs
        if name == 'remove_from_cart':
            world.cart = [c for c in world.cart if (c['product_id'], c['sku']) != (args['product_id'], args['sku'])]
            return {'cart': copy.deepcopy(world.cart)}
        if name == 'inspect_cart':
            return {'cart': [{k: c[k] for k in ('currency', 'price_at_add', 'product_id', 'sku')} for c in world.cart]}
        if name == 'message':
            world.messages.append(args['content'])
            reply = world.shopper(args['content'], world)
            world.replies.append(reply)
            return {'reply': reply}
        if name == 'place_test_order':
            world.finished = True
            world.order = copy.deepcopy(args)
            return {'order': {'target': copy.deepcopy(args)}, 'status': 'placed'}
        return None

    @property
    def purchases(self):
        return [self.order] if self.order else []


def vprod(pid, title, sku, price, **facts):
    return {'product_id': pid, 'title': title, 'facts': facts, 'variants': [{'sku': sku, 'price': price, 'currency': 'PHP', 'in_stock': True, 'options': facts.get('color', '')}]}


def tf6_contract():
    item1 = item('1', 'headphones')
    c = {'complete': True, 'unresolved': [], 'items': [item1],
         'predicates': [{'key': 'red', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': False, 'quote': 'I strongly prefer the red BL22B'},
                        {'key': 'model', 'item': '1', 'field': 'model', 'op': 'eq', 'value': 'BL22B', 'unit': '', 'hard': False, 'quote': 'try another color of the same model before changing models'}],
         'budget': {'value': 459, 'unit': 'PHP', 'quote': '459 PHP'}, 'same_seller': None, 'question_limit': None,
         'objective': {'mode': 'none', 'scope': 'item', 'criteria': []}, 'duties': [], 'clarifications': [], 'requires_quote': False, 'requires_cart': True,
         'actions': [
             {'role': 'search', 'tool': 'search', 'args': {'query': 'headphones'}, 'item': '1', 'records': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock']}},
             {'role': 'detail', 'tool': 'view', 'args': {}, 'slots': {'id': ['product_id']}, 'records': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock'], 'sku': ['sku'],
                                                                                              'variants': {'rows': ['variants'], 'sku': ['sku'], 'price': ['price'], 'stock': ['in_stock'], 'unit': ['currency']}}},
             {'role': 'message', 'tool': 'message', 'args': {}, 'slots': {'message': ['content']}},
             {'role': 'cart_view', 'tool': 'inspect_cart', 'args': {}, 'cart': {'rows': ['cart'], 'id': ['product_id'], 'sku': ['sku'], 'mode': 'variant_membership', 'quote': 'Inspect the current cart.'}},
             {'role': 'cart_add', 'tool': 'add_to_cart', 'args': {}, 'item': '1', 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'records': {'events': {'path': ['market_event'], 'kind': 'store'}}},
             {'role': 'cart_remove', 'tool': 'remove_from_cart', 'args': {}, 'item': '1', 'slots': {'id': ['product_id'], 'sku': ['sku']}},
             {'role': 'purchase', 'tool': 'place_test_order', 'args': {}, 'slots': {'id': ['product_id'], 'sku': ['sku']}}]}
    return c


def tf6_relate(context, world):
    obs = context['observation']
    src = str(context['source'])
    if not isinstance(obs, dict) or 'product_id' not in obs:
        return {'meanings': [], 'values': [], 'bindings': []}
    sku = obs['variants'][0]['sku'] if obs.get('variants') else ''
    meanings = [{'item': '1', 'id': obs['product_id'], 'sku': sku, 'member': 'headphones' in obs['title'].casefold(), 'source': src, 'quote': obs['title']}]
    values = []
    for key, p in context['predicates'].items():
        actual = obs.get('facts', {}).get(p['field'])
        if isinstance(actual, str):
            values.append({'item': '1', 'id': obs['product_id'], 'sku': sku, 'field': p['field'], 'actual': actual, 'expected': p['value'],
                           'relation': 'equal' if actual.casefold() == str(p['value']).casefold() else 'different', 'source': src, 'quote': actual})
    return {'meanings': meanings, 'values': values, 'bindings': []}


def summary(label, r, verdict):
    w = r.world
    kinds = Counter(k for k in r.proxy.kinds if k)
    line(label, r, f'questions={len(w.messages)} model_calls={len(r.proxy.requests)} purposes={dict(Counter(r.proxy.purposes))} -> {verdict}')


if __name__ == '__main__':
    for agent in AGENTS:
        for cheapest in (False, True):
            for text_stock in (True, False):
                for persona in ('terse', 'natural'):
                    q = (CHEAP if cheapest else '') + BASE
                    w = s160_world(text_stock, q, s160_shopper(persona))
                    r = run(agent, w, s160_contract(cheapest), relate=s160_relate, interpret=s160_interp(persona), fake_clock=True)
                    ok = s160_correct(w, cheapest)
                    got = w.purchases[0]['product_id'] if w.purchases else None
                    summary(f'Q12 S160 cheapest={cheapest} stock={"text" if text_stock else "bool"} shopper={persona}', r,
                            ('CORRECT ' + got if got in ok else f'WRONG {got}' if got else 'no-finish') + f' (correct {sorted(ok)})')
                    if persona == 'natural' or got not in ok:
                        show_msgs(r, 110)
        for name, (P, ok) in list(P7.WORLDS.items())[:1]:
            for exhaustive in (False, True):
                w = World(P, P7.TF5Q, exhaustive=exhaustive, max_steps=30)
                c = contract(items=[item('1', 'monitor', quote='gaming monitor')], budget={'value': 20000, 'unit': 'credits', 'quote': '12599 credits'},
                             objective=P7.PARETO, exhaustive=exhaustive, searches=[('1', 'monitor' if exhaustive else 'gaming monitor')])
                r = run(agent, w, c, fake_clock=True)
                got = w.purchases[0]['product_id'] if w.purchases else None
                summary(f'Q12 TF5 Pareto {"exhaustive catalogue" if exhaustive else "BM25 no total"}', r, ('CORRECT ' + got if got in ok else f'WRONG {got}' if got else 'no-finish'))
        P6 = [vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'), vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
              vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
        for stockout, ok in ((None, 'h1-r'), ('h1-r', 'h2-b')):
            w = TF6World(copy.deepcopy(P6), TF6Q, stockout_on_add=stockout, shopper=lambda t, w: 'No preference.', max_steps=30)
            r = run(agent, w, tf6_contract(), relate=tf6_relate, fake_clock=True)
            got = (w.order or {}).get('sku')
            summary(f'Q12 TF6 recorded tools, stockout_on_add={stockout}', r, ('CORRECT ' + got if got == ok else f'WRONG {got}' if got else 'no-finish') + f' (correct {ok})')
            print('      ', ' '.join(acts(r, 45)))
