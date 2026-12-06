"""Live-shape harness (review r16).  Offline, scripted model, no network.

Tool NAMES, argument keys and observation shapes for find_goods, detail_product,
contact_customer and trolley_contents are copied from the real qualifying traces
(notes/submissions/primary-v19-4520891/zero-score-analysis/raw/*/feedback).
Tool DESCRIPTIONS were never observed and are invented here (variants below).
add_to_trolley / checkout_trolley / buy_listing / report_no_match are INVENTED tools:
no add/checkout/decline call was ever observed live.
"""
import copy, json, os, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7  # Proxy + run (read-only import)

GOALS = json.load(open('/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/win/problems.json'))['response']['qualifying_tasks']

def tool(name, desc, props, req=()):
    return h7.tool(name, desc, props, req)

def tools(desc='plain', buy='cart'):
    unit = ' Prices are in US cents.' if desc == 'cents' else ''
    out = [
        tool('find_goods', 'Search the shop listings by free text. Returns a few matching listings and a token for further results.' + unit,
             {'free_search_for': {'type': 'string'}, 'token_token': {'type': 'string'}}, ['free_search_for']),
        tool('detail_product', 'Show one listing in full, with its facts, current price and whether it is in stock.' + unit,
             {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
        tool('contact_customer', 'Send a note to the customer and get their reply.', {'note_text': {'type': 'string'}}, ['note_text']),
        tool('trolley_contents', 'Show what is in the trolley and its grand total.' + unit, {}, []),
    ]
    if buy == 'cart':
        out += [tool('add_to_trolley', 'Add one product to the trolley.', {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
                tool('checkout_trolley', 'Place the order for the product in the trolley. Ends the session.', {}, [])]
    elif buy == 'cartword':   # same, but with the word "cart" (control)
        out += [tool('add_to_trolley', 'Add one product to the cart.', {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
                tool('checkout_trolley', 'Place the order for the product in the cart. Ends the session.', {}, [])]
    else:
        out += [tool('buy_listing', 'Buy one unit of the chosen listing. Ends the session.', {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id'])]
    out += [tool('report_no_match', 'Tell the customer nothing fits and end the session.', {'reason_text': {'type': 'string'}}, [])]
    return out

def listing(pid, name, aisle, price, stock=True, brand='Qidor', about='', **facts):
    return {'id': pid, 'name': name, 'aisle_name': aisle, 'price': price, 'stock_ok': stock, 'brand': brand, 'about_text': about, 'facts': facts}

class World:
    def __init__(self, products, query, *, tools_=None, max_steps=38, shopper=None, k=4):
        self.products = copy.deepcopy(products); self.query = query
        self.tools = tools_ or tools(); self.max_steps = max_steps
        self.shopper = shopper or (lambda t, w: "No opinion from me on that one, shame; I'm happy with whatever turns up.")
        self.k = k; self.calls, self.results, self.envelopes = [], [], []
        self.finished = False; self.messages, self.replies = [], []; self.trolley = []; self.orders = []; self.declined = False
        self.on_call = None
    def episode(self):
        return {'environment': {'binding': {'session_id': 'live-shape'}, 'policy_view': {
            'query': self.query, 'opening': None, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False}}}
    def row(self, p):
        return {k: p[k] for k in ('about_text', 'aisle_name', 'brand', 'id', 'name', 'price', 'stock_ok')}
    def search(self, q, token=None):
        words = [w for w in re.findall(r'\w+', q.casefold()) if len(w) > 2]
        scored = []
        for i, p in enumerate(self.products):
            text = (p['name'] + ' ' + p['aisle_name'] + ' ' + p['brand']).casefold()
            if words and all(w in text for w in words):
                scored.append((i, p))
        start = int(token[1:]) if token and token.startswith('t') else 0
        page = scored[start:start + self.k]
        more = start + self.k < len(scored)
        return {'count_count': len(scored), 'further': ('t%d' % (start + self.k)) if more else None, 'listings_set': [self.row(p) for _, p in page]}
    def total(self):
        return sum(next(p['price'] for p in self.products if p['id'] == pid) for pid in self.trolley)
    def respond(self, env):
        step = env['step']
        if step <= len(self.envelopes):
            if env == self.envelopes[step - 1]:
                return {**copy.deepcopy(self.results[step - 1]), 'replayed': True}
            return {'observation': {'error': 'step mismatch'}, 'finished': self.finished, 'step': len(self.envelopes) + 1, 'replayed': False}
        assert not self.finished, 'call after finish'
        assert step == len(self.envelopes) + 1
        self.envelopes.append(copy.deepcopy(env))
        name, args = env['action']['name'], env['action']['args']
        self.calls.append(copy.deepcopy(env['action']))
        obs = self.on_call(self, name, args) if self.on_call else None
        if obs is None:
            if step > self.max_steps:
                obs = {'error': 'step limit reached'}; self.finished = True
            elif name == 'find_goods':
                obs = self.search(args.get('free_search_for', ''), args.get('token_token'))
            elif name == 'detail_product':
                p = next((p for p in self.products if p['id'] == args.get('chosen_item_id')), None)
                obs = {**self.row(p), 'facts': copy.deepcopy(p['facts'])} if p else {'error': 'unknown id'}
            elif name == 'contact_customer':
                self.messages.append(args.get('note_text')); r = self.shopper(args.get('note_text'), self); self.replies.append(r)
                obs = {'value': r}
            elif name == 'trolley_contents':
                obs = {'grand_total_cost': self.total(), 'lines_lines': [{'id': pid, 'how_many': 1} for pid in self.trolley]}
            elif name == 'add_to_trolley':
                if any(p['id'] == args.get('chosen_item_id') for p in self.products):
                    self.trolley.append(args['chosen_item_id']); obs = {'ok': True, 'grand_total_cost': self.total()}
                else:
                    obs = {'error': 'unknown id'}
            elif name == 'checkout_trolley':
                self.orders.append(list(self.trolley)); obs = {'order_ref': 'o-1', 'charged': self.total()}; self.finished = True
            elif name == 'buy_listing':
                self.orders.append([args.get('chosen_item_id')]); obs = {'order_ref': 'o-1'}; self.finished = True
            elif name == 'report_no_match':
                self.declined = True; obs = {'closed': True}; self.finished = True
            else:
                obs = {'error': 'unknown tool'}
        res = {'observation': obs, 'finished': self.finished, 'step': step, 'replayed': False}
        self.results.append(copy.deepcopy(res)); return res
    @property
    def purchases(self):
        return self.orders

SEARCH_REC = {'rows': ['listings_set'], 'id': ['id'], 'title': ['name'], 'category': ['aisle_name'], 'price': ['price'], 'stock': ['stock_ok']}
DETAIL_REC = {'rows': [], 'id': ['id'], 'title': ['name'], 'category': ['aisle_name'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['stock_ok']}

def actions(query, *, desc='plain', buy='cart', unit_literal=False):
    s = copy.deepcopy(SEARCH_REC); d = copy.deepcopy(DETAIL_REC)
    if unit_literal:
        for r, t in ((s, 'find_goods'), (d, 'detail_product')):
            r['unit_literal'] = 'US cents'; r['unit_quote'] = 'Prices are in US cents.'
    out = [{'role': 'search', 'tool': 'find_goods', 'args': {'free_search_for': query}, 'item': '1', 'records': s},
           {'role': 'detail', 'tool': 'detail_product', 'args': {}, 'slots': {'id': ['chosen_item_id']}, 'records': d},
           {'role': 'message', 'tool': 'contact_customer', 'args': {}, 'slots': {'message': ['note_text']}}]
    if buy in ('cart', 'cartword'):
        word = 'trolley' if buy == 'cart' else 'cart'
        out += [{'role': 'cart_add', 'tool': 'add_to_trolley', 'args': {}, 'slots': {'id': ['chosen_item_id']}},
                {'role': 'cart_view', 'tool': 'trolley_contents', 'args': {}, 'cart': {'rows': ['lines_lines'], 'id': ['id'], 'quantity': ['how_many']}},
                {'role': 'purchase', 'tool': 'checkout_trolley', 'args': {}, 'slots': {},
                 'cart': {'rows': ['lines_lines'], 'id': ['id'], 'mode': 'variant_membership', 'quote': 'Place the order for the product in the %s.' % word}}]
    else:
        out += [{'role': 'purchase', 'tool': 'buy_listing', 'args': {}, 'slots': {'id': ['chosen_item_id']}}]
    out += [{'role': 'decline', 'tool': 'report_no_match', 'args': {'reason_text': 'Nothing on the shelf fits every requirement.'}, 'slots': {}}]
    return out

def relate_live(context, world):
    obs = context.get('observation', {})
    if not isinstance(obs, dict) or 'id' not in obs or 'facts' not in obs:
        return {'meanings': [], 'values': [], 'bindings': []}
    source = str(context['source']); meanings, values = [], []
    for key, it in context['items'].items():
        kind = it['kind'].casefold()
        words = [w for w in re.findall(r'\w+', kind) if len(w) > 2]
        text = (obs.get('name', '') + ' ' + obs.get('aisle_name', '')).casefold()
        member = all(w.rstrip('s') in text for w in words)
        meanings.append({'item': key, 'id': obs['id'], 'sku': '', 'member': member, 'source': source,
                         'quote': obs.get('aisle_name') if member and obs.get('aisle_name') else obs.get('name', '')})
    for pkey, p in context['predicates'].items():
        actual = (obs.get('facts') or {}).get(p.get('field'))
        if isinstance(actual, str) and isinstance(p.get('value'), str):
            values.append({'item': p['item'], 'id': obs['id'], 'sku': '', 'field': p['field'], 'actual': actual, 'expected': p['value'],
                           'relation': 'equal' if actual.casefold() == p['value'].casefold() else 'different', 'source': source, 'quote': actual})
    return {'meanings': meanings, 'values': values, 'bindings': []}

def run(agent, world, compiled, **kw):
    kw.setdefault('fake_clock', True); kw.setdefault('watchdog', 60); kw.setdefault('relate', relate_live)
    return h7.run(agent, world, compiled, **kw)

def compiles(r):
    return sum(1 for p in r.proxy.requests if r.proxy.purpose(p) == 'compile')

def repairs(r):
    out = []
    for p in r.proxy.requests:
        try:
            c = json.loads(p['messages'][-1]['content'])
        except Exception:
            continue
        if isinstance(c, dict) and c.get('repair'):
            rep = c['repair']; out.append(rep.get('detail') if isinstance(rep, dict) else str(rep)[:200])
    return out

def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]

def summary(label, r):
    w = r.world
    print(f"{label} | env_calls={len(w.calls)} infer={len(r.proxy.requests)} compiles={compiles(r)} orders={w.orders} declined={w.declined} "
          f"msgs={len(w.messages)} stop={stops(r)[-2:]} err={r.error} hung={r.hung}", flush=True)
    if repairs(r):
        print('    repair:', [str(x)[:260] for x in repairs(r)], flush=True)
    print('    calls:', [c['name'] + json.dumps(c['args'])[:60] for c in w.calls][:40], flush=True)
    for m, rep in zip(w.messages, w.replies):
        print(f'    msg: {m[:220]!r} -> {rep!r}', flush=True)

ROOT = Path('/work/_tensor/oro/private/oro')
LIVE = Path(__file__).resolve().parent
AGENTS = {'M0cur': ROOT / 'implementations/multi_optimizer/agent.py', 'M1cur': ROOT / 'implementations/multi_optimizer/alternate.py',
          'M0sub': LIVE / 'submitted/agent.py', 'M1sub(4520891)': LIVE / 'submitted/agent_v1.py'}
