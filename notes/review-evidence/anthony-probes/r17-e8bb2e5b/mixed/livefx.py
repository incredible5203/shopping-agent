"""Live-shaped ORO world (from the released `mind` traces) + honest scripted models for X0 and X1.

Observed live surface (released traces): find_goods(free_search_for, token_token) ->
{count_count, further, listings_set:[{id,name,brand,aisle_name,about_text,price,stock_ok}]};
detail_product(chosen_item_id) -> flat {id,name,brand,aisle_name,about_text,facts,price,stock_ok};
contact_customer(note_text) -> {value}; trolley_contents() -> {grand_total_cost, lines_lines}.
GUESSED (never observed live): every tool description, the add/order/decline tools and their
observations, the message-limit behaviour, and whether any description states the price unit.
"""
import copy, json, re, sys, os
from types import SimpleNamespace
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, goals as live_goals

GOAL = {t['task_id']: t['goal_text'] for t in live_goals()}

# Indifference replies actually observed from the live shopper (released traces).
LIVE_INDIFFERENT = [
    "Pick whichever you like, I won't be fussed.",
    "No opinion from me on that one, shame; I'm happy with whatever turns up.",
    "Ja, anything works on that front; I'm not casting a lead.",
    "I'm open on that, so pick from whatever's on the shelf.",
    "Nothing in particular comes to mind, so surprise me.",
    "I'll leave that open, because honestly any option suits me.",
]
LIVE_WITHDRAW_REPLY = "Any of them will do for me, since I'm just here to tick the box."
LIVE_CONFUSED = "I'm afraid that was all Greek to me, ja, so could you give it to me again?"


def P(pid, name, price, facts, *, stock=True, aisle='', brand='Vexo', about='', member=True):
    return {'id': pid, 'name': name, 'brand': brand, 'aisle_name': aisle, 'about_text': about, 'price': price,
            'stock_ok': stock, 'facts': facts, 'member': member}


def dual(d):
    """Live facts often carry both 'input voltage' and 'input_voltage'."""
    out = {}
    for k, v in d.items():
        out[k] = v
        if ' ' in k:
            out[k.replace(' ', '_')] = v
    return out


# ------------------------------------------------------------------ tasks (real goal text)
def tasks():
    T = {}
    # Routers: three real listings (100-240 v, price 18) + two synthetic 5V routers.
    routers = [
        P('p-23bcabd1f236', 'Vextaka Archer AX12 AX1500 Dual-Band Gigabit Wi-Fi 6 Router', 18, dual({'input voltage': '100-240 v', 'power consumption': '1-500', 'wifi standard': 'wifi 6'}), aisle='Routers'),
        P('p-a5e4132ef67d', 'Vextaka Deco E4 AC1200 Home Mesh Wi-Fi 5 Dual Band', 18, dual({'input voltage': '100-240 v', 'power consumption': '1-500', 'wifi standard': 'wifi 5'}), aisle='Routers'),
        P('p-8fa5c82a26a9', 'TP-Link Deco X50 AX3000 Whole Home Mesh WiFi', 18, dual({'input voltage': '100-240 v', 'power consumption': '6-10', 'wifi standard': 'wifi 6'}), aisle='Routers'),
        P('p-r5v1', 'Pocket travel router USB powered 5V', 1200, dual({'input voltage': '5v', 'power consumption': '1-5', 'wifi standard': 'wifi 5'}), aisle='Routers'),
        P('p-r5v2', 'Mini 4G router 5V micro-USB input', 1400, dual({'input voltage': '5v', 'power consumption': '1-5', 'wifi standard': 'wifi 4'}), aisle='Routers'),
    ]
    T['t-0040fbe66b'] = dict(kind='Routers', search=['router 5V input', 'router'], budget=1500, cheapest=True, products=routers,
                             reqs=[('input voltage', 'eq', '5v', 'the input voltage has to read 5V')])
    T['t-0040fbe66b/nofit'] = dict(T['t-0040fbe66b'], products=[p for p in routers if not p['id'].startswith('p-r5v')], goal_id='t-0040fbe66b')
    colas = [
        P('p-cola1', 'Vexbelvo Original Taste Pet Bottle 500 ml', 18, dual({'pack type': 'single', 'packaging type': 'bottle', 'flavour': 'original'}), aisle='Soft Drinks'),
        P('p-cola2', 'Vexbelvo Cola 12 x 330 ml cans multipack', 120, dual({'pack type': 'multipack', 'packaging type': 'can', 'flavour': 'original'}), aisle='Soft Drinks'),
        P('p-cola3', 'Fizzo Cola can 330 ml', 25, dual({'pack type': 'single', 'packaging type': 'can', 'flavour': 'cherry'}), aisle='Soft Drinks'),
    ]
    T['t-3254025544'] = dict(kind='cola', search=['cola'], budget=126, cheapest=False, products=colas,
                             reqs=[('pack type', 'eq', 'single', 'the single pack type I want')])
    jams = [
        P('p-jam1', 'LUDYS Coco Jam Regular Special 250 g', 157, dual({'pack type': 'regular', 'flavour': 'coconut', 'packaging type': 'jar'}), aisle='Jams & Marmalades'),
        P('p-jam2', 'Orchard Apricot Jam catering tub 3 kg', 509, dual({'pack type': 'large serve', 'flavour': 'apricot', 'packaging type': 'tub'}), aisle='Jams & Marmalades'),
        P('p-jam3', 'Seville Marmalade 450 g', 446, dual({'pack type': 'regular', 'flavour': 'orange', 'packaging type': 'jar'}), aisle='Jams & Marmalades'),
    ]
    T['t-dea5de2a48'] = dict(kind='jam or marmalade', search=['jam', 'marmalade'], budget=665, cheapest=False, products=jams,
                             reqs=[('pack type', 'eq', 'large serve', 'in the large serve pack type')])
    shirts = [
        P('p-sh1', 'O482s Unisex tshirt White', 70, dual({'fabric': 'cotton', 'fit': 'regular', 'color': 'white'}), aisle='Shirts'),
        P('p-sh2', 'Classic polyester work shirt', 95, dual({'fabric': 'polyester', 'fit': 'regular', 'color': 'blue'}), aisle='Shirts'),
        P('p-sh3', 'Linen blend shirt', 112, dual({'fabric': 'linen', 'fit': 'slim', 'color': 'beige'}), aisle='Shirts'),
    ]
    T['t-9bcd8e8a37'] = dict(kind='shirt', search=['polyester shirt', 'shirt'], budget=405, cheapest=False, products=shirts,
                             reqs=[('fabric', 'eq', 'polyester', "it's got to be polyester")])
    sweaters = [
        P('p-sw1', "Women's cable knit cardigan brown", 2290, dual({'color': 'brown', 'fit': 'regular', 'material': 'acrylic'}), aisle="Women's Sweaters & Cardigans"),
        P('p-sw2', "Women's crew neck sweater brown", 2590, dual({'color': 'brown', 'fit': 'relaxed', 'material': 'wool blend'}), aisle="Women's Sweaters & Cardigans"),
        P('p-sw3', "Women's V-neck sweater black", 2190, dual({'color': 'black', 'fit': 'regular', 'material': 'acrylic'}), aisle="Women's Sweaters & Cardigans"),
    ]
    T['t-b47de9595e'] = dict(kind="women's sweater or cardigan", search=["brown women's sweater", 'cardigan'], budget=4800, cheapest=True, products=sweaters,
                             reqs=[('color', 'eq', 'brown', 'Brown is the colour that counts here')])
    candy = [
        P('p-ca1', 'Rainbow lollipops jar 40 pieces', 150, dual({'packaging type': 'jar', 'flavour': 'mixed fruit'}), aisle='Lollipops & Hard Candy'),
        P('p-ca2', 'Fruit drops hard candy bag', 90, dual({'packaging type': 'bag', 'flavour': 'mixed fruit'}), aisle='Lollipops & Hard Candy'),
        P('p-ca3', 'Mint hard candy jar', 199, dual({'packaging type': 'jar', 'flavour': 'mint'}), aisle='Lollipops & Hard Candy'),
    ]
    T['t-43bc201724'] = dict(kind='lollipops & hard candy', search=['lollipops jar', 'hard candy'], budget=167, cheapest=False, products=candy,
                             reqs=[('packaging type', 'eq', 'jar', 'the packaging type should be a jar')])
    mj = [
        P('p-mj1', 'GaitGems Womens Flat Mary Jane Shoes brown', 353, dual({'color': 'brown', 'material': 'synthetic', 'closure': 'buckle'}), aisle='Mary Janes'),
        P('p-mj2', 'Classic leather mary janes brown', 588, dual({'color': 'brown', 'material': 'leather', 'closure': 'strap'}), aisle='Mary Janes'),
        P('p-mj3', 'Mary jane school shoes black', 299, dual({'color': 'black', 'material': 'synthetic', 'closure': 'buckle'}), aisle='Mary Janes'),
    ]
    T['t-cfa0144fb0'] = dict(kind='mary janes', search=['brown mary janes', 'mary janes'], budget=1300, cheapest=False, products=mj,
                             reqs=[('color', 'eq', 'brown', 'mary janes in brown'), ('material', 'ne', 'leather', 'Cross off anything with material leather')])
    hoodies = [
        P('p-hd1', 'Slim Fit Short Sleeve Hoodie', 900, dual({'size': 'large', 'sleeve length': 'short', 'color': 'grey'}), aisle='Sweatshirts & Hoodies'),
        P('p-hd2', 'Crewneck Sweatshirt (Heavy Blend)', 3199, dual({'size': 'large', 'sleeve length': 'long', 'color': 'navy'}), aisle='Sweatshirts & Hoodies'),
        P('p-hd3', 'Zip hoodie fleece', 3353, dual({'size': 'large', 'sleeve length': 'long', 'color': 'black'}), aisle='Sweatshirts & Hoodies'),
        P('p-hd4', 'Pullover hoodie', 3000, dual({'size': 'medium', 'sleeve length': 'long', 'color': 'red'}), aisle='Sweatshirts & Hoodies'),
    ]
    T['t-a9bf915ffc'] = dict(kind='sweatshirts and hoodies', search=['sweatshirts and hoodies large', 'hoodie'], budget=6550, cheapest=True, products=hoodies,
                             reqs=[('size', 'eq', 'large', 'where the size is large'), ('sleeve length', 'ne', 'short', 'Cross off anything with sleeve length short')])
    for k, v in T.items():
        v.setdefault('goal_id', k)
        v['goal'] = GOAL[v['goal_id']]
        v['task'] = k
    return T


SIMPLE_GOAL = 'I want a router where the input voltage is 5v. I can spend 1500 US cents. In stock only, please.'


def control_task(**over):
    t = dict(tasks()['t-0040fbe66b'])
    t['products'] = [dict(p, aisle_name='router') for p in t['products']]
    t.update(goal=SIMPLE_GOAL, cheapest=False, task='control-simple', kind='router', reqs=[('input voltage', 'eq', '5v', 'the input voltage is 5v')])
    t.update(over)
    return t


# ------------------------------------------------------------------ world
class LiveWorld:
    def __init__(self, task, *, tools='A', unit_declared=True, category_key='aisle_name', reply='live', max_steps=38,
                 qlimit=3, page=4, complete_desc=False, meta='live', meaning_reply=None):
        self.t = task
        self.goal = task['goal']
        self.products = copy.deepcopy(task['products'])
        self.budget = task['budget']
        self.tools_variant, self.unit_declared, self.category_key = tools, unit_declared, category_key
        self.reply_mode, self.max_steps, self.qlimit, self.page = reply, max_steps, qlimit, page
        self.complete_desc = complete_desc
        self.meta = meta
        self.meaning_reply = meaning_reply
        self.calls, self.obs, self.cart, self.messages, self.replies = [], [], [], [], []
        self.orders, self.declined, self.finished, self.limit_hit = [], None, False, False
        self.indiff_i = 0
        self.N = self._names()
        self.tools = self._tools()

    def _names(self):
        base = {'search': 'find_goods', 'detail': 'detail_product', 'message': 'contact_customer', 'cart': 'trolley_contents'}
        if self.tools_variant in ('A', 'Acart'):
            base.update(add='put_in_trolley', order='checkout_trolley', decline='give_up_search', qty=None, decline_arg='why_text')
        elif self.tools_variant == 'B':
            base.update(add='trolley_add', order='pay_for_trolley', decline='nothing_suitable', qty='how_many', decline_arg='note_text')
        else:   # 'C': cart vocabulary
            base.update(add='add_to_trolley', order='place_trolley_order', decline='decline_request', qty='how_many', decline_arg='why_text')
        return base

    def _tools(self):
        N = self.N
        unit = ' Prices are whole numbers in US cents.' if self.unit_declared else ''
        sdesc = ('Search the shop listings by free text. Returns up to four listings per page in listings_set, the number of matches in '
                 'count_count, and a further token for the next page (null when there are no more).' + unit)
        if self.complete_desc:
            sdesc = ('Lists all listings in the requested category matching the query, as listings_set; total is the number of matches and '
                     'has_more is false on the last page.' + unit)
        def fn(name, desc, props, req):
            return {'type': 'function', 'function': {'name': name, 'description': desc,
                    'parameters': {'type': 'object', 'properties': props, 'required': req, 'additionalProperties': False}}}
        out = [fn(N['search'], sdesc, {'free_search_for': {'type': 'string'}, 'token_token': {'type': 'string'}}, ['free_search_for']),
               fn(N['detail'], 'Open one listing by its id to see its full details and facts.' + unit, {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
               fn(N['message'], 'Send a note to the shopper and get their reply.', {'note_text': {'type': 'string'}}, ['note_text']),
               fn(N['cart'], 'Show the lines currently in the trolley and their grand total.', {}, [])]
        if self.tools_variant in ('A', 'Acart'):
            out += [fn(N['add'], 'Put one unit of a listing into the %s.' % ('cart' if self.tools_variant == 'Acart' else 'trolley'), {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
                    fn(N['order'], 'Place the order for everything in the trolley. Ends the session.', {}, []),
                    fn(N['decline'], 'End the session without buying anything, telling the shopper nothing suitable was found.', {'why_text': {'type': 'string'}}, ['why_text'])]
        elif self.tools_variant == 'C':
            out += [fn(N['add'], 'Add a quantity of a listing to the cart.', {'chosen_item_id': {'type': 'string'}, 'how_many': {'type': 'integer', 'minimum': 1}}, ['chosen_item_id', 'how_many']),
                    fn(N['order'], 'Place the order for everything in the cart. Ends the session.', {}, []),
                    fn(N['decline'], 'Decline the request when nothing suitable is found. Ends the session.', {'why_text': {'type': 'string'}}, ['why_text'])]
        else:
            out += [fn(N['add'], 'Add a quantity of a listing to the trolley.', {'chosen_item_id': {'type': 'string'}, 'how_many': {'type': 'integer', 'minimum': 1}}, ['chosen_item_id', 'how_many']),
                    fn(N['order'], 'Pay for the trolley and finish the visit.', {}, []),
                    fn(N['decline'], 'Tell the shopper nothing matched and end the visit.', {'note_text': {'type': 'string'}}, ['note_text'])]
        return out

    def episode(self):
        pv = {'query': self.goal, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False, 'opening': None}
        return {'environment': {'binding': {'session_id': 'anthony-r16-live'}, 'policy_view': pv}}

    # --- records
    def listing(self, p):
        r = {k: p[k] for k in ('about_text', 'aisle_name', 'brand', 'id', 'name', 'price', 'stock_ok')}
        if self.category_key != 'aisle_name':
            r[self.category_key] = r.pop('aisle_name')
        return r

    def detail(self, p):
        r = self.listing(p)
        r['facts'] = copy.deepcopy(p['facts'])
        return r

    def prod(self, pid):
        return next((p for p in self.products if p['id'] == pid), None)

    def cart_obs(self):
        lines = [{'id': l['id'], 'name': self.prod(l['id'])['name'], 'price': self.prod(l['id'])['price'], 'how_many': l['qty']} for l in self.cart]
        return {'grand_total_cost': sum(l['price'] * l['how_many'] for l in lines), 'lines_lines': lines}

    # --- truth
    def eligible(self, p):
        if not p['member'] or not p['stock_ok'] or p['price'] > self.budget:
            return False
        for f, op, v, _ in self.t['reqs']:
            have = str(p['facts'].get(f, '')).casefold()
            if op == 'eq' and have != v.casefold():
                return False
            if op == 'ne' and have == v.casefold():
                return False
        return True

    def correct_ids(self):
        ok = [p for p in self.products if self.eligible(p)]
        if self.t.get('cheapest') and ok:
            m = min(p['price'] for p in ok)
            ok = [p for p in ok if p['price'] == m]
        return {p['id'] for p in ok}

    def verdict(self):
        if self.orders:
            ids = {l['id'] for l in self.orders[-1]}
            good = self.correct_ids()
            return ('CORRECT-BUY ' if ids <= good and len(ids) == 1 else 'WRONG-BUY ') + ','.join(sorted(ids))
        if self.declined:
            return 'DECLINE ' + ('(correct)' if not self.correct_ids() else '(WRONG)')
        return 'UNFINISHED'

    # --- shopper
    def shopper(self, text):
        t = text.casefold()
        if 'withdraw' in t:
            return 'Yes.' if self.reply_mode == 'control' else LIVE_WITHDRAW_REPLY
        if re.search(r'^did ".*" mean', t):
            return self.meaning_reply or ('Yes.' if self.reply_mode == 'control' else LIVE_CONFUSED)
        if re.search(r'your requested', t) and 'requirement for' not in t:
            pid = next((p['id'] for p in self.products if p['id'].casefold() in t), None)
            p = self.prod(pid) if pid else None
            return 'Yes.' if p and p['member'] else 'No.'
        m = re.search(r'requirement for (.+?)\?|preferred (.+?) for|preference for (.+?)\?', t)
        if m:
            asked = next(g for g in m.groups() if g).strip()
            for f, op, v, quote in self.t['reqs']:
                if f.replace('_', ' ') in asked:
                    return 'As I said: %s.' % quote
            if self.reply_mode == 'control':
                return 'No preference.'
            r = LIVE_INDIFFERENT[self.indiff_i % len(LIVE_INDIFFERENT)] if self.reply_mode == 'live' else self.reply_mode
            self.indiff_i += 1
            return r
        if re.search(r'us cents|spend|budget', t):
            return (getattr(self, 'money_reply', None) or 'Yes, that is my limit: no more than {b} US cents.').format(b=self.budget)
        if re.search(r'\b(may i|shall i|can i|ok to|okay to|go ahead|should i)\b.*\b(order|buy|purchase|place|checkout)\b', t):
            return 'Yes, go ahead.'
        return LIVE_CONFUSED

    # --- environment
    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        assert not self.finished, 'call after finish'
        a = copy.deepcopy(envelope['action'])
        self.calls.append(a)
        obs = self.handle(a['name'], a['args'])
        self.obs.append(copy.deepcopy(obs))
        if len(self.calls) >= self.max_steps:
            self.finished = True
        return {'observation': obs, 'finished': self.finished, 'step': len(self.calls)}

    def search_rows(self, text):
        words = [w for w in re.findall(r'[a-z0-9]+', text.casefold()) if len(w) > 1]
        scored = []
        for p in self.products:
            hay = (p['name'] + ' ' + p['aisle_name']).casefold()
            hits = sum(1 for w in words if w in hay or w.rstrip('s') in hay)
            if words and hits == len(words):
                scored.append((-hits, p['id'], p))
        return [p for _, _, p in sorted(scored)]

    def handle(self, name, args):
        N = self.N
        if name == N['search']:
            rows = self.search_rows(args.get('free_search_for', ''))
            start = int(args.get('token_token', 'tok0')[3:] or 0) if str(args.get('token_token', '')).startswith('tok') else 0
            page = rows[start:start + self.page]
            nxt = 'tok%d' % (start + self.page) if start + self.page < len(rows) else None
            if self.meta == 'complete':   # CONTROL ONLY: explicit total/has_more/complete, not the live shape
                return {'total': len(rows), 'has_more': nxt is not None, 'complete': nxt is None and start == 0, 'returned': len(page), 'further': nxt, 'listings_set': [self.listing(p) for p in page]}
            return {'count_count': len(rows), 'further': nxt, 'listings_set': [self.listing(p) for p in page]}
        if name == N['detail']:
            p = self.prod(args.get('chosen_item_id'))
            return self.detail(p) if p else {'error': 'unknown listing'}
        if name == N['message']:
            text = str(args.get('note_text', ''))
            self.messages.append(text)
            if self.qlimit is not None and len(self.messages) > self.qlimit:
                self.limit_hit = True
                return {'value': None, 'error': 'message allowance used up'}
            r = self.shopper(text)
            self.replies.append((text, r))
            return {'value': r}
        if name == N['cart']:
            return self.cart_obs()
        if name == N['add']:
            p = self.prod(args.get('chosen_item_id'))
            if not p:
                return {'error': 'unknown listing'}
            line = next((l for l in self.cart if l['id'] == p['id']), None)
            q = args.get(N['qty'], 1) if N['qty'] else 1
            if line:
                line['qty'] += q
            else:
                self.cart.append({'id': p['id'], 'qty': q})
            return self.cart_obs()
        if name == N['order']:
            if not self.cart:
                return {'error': 'trolley is empty'}
            self.orders.append([dict(l) for l in self.cart])
            self.finished = True
            return dict(self.cart_obs(), order_ref='o-1')
        if name == N['decline']:
            self.declined = dict(args)
            self.finished = True
            return {'value': 'Session closed without a purchase.'}
        return {'error': 'unknown tool'}

    def short(self):
        out = []
        for c in self.calls:
            a = c['args']
            if c['name'] == self.N['message']:
                out.append('MSG(%s)' % a.get('note_text', '')[:70])
            else:
                out.append('%s(%s)' % (c['name'], ','.join(str(v)[:24] for v in a.values())))
        return out


# ------------------------------------------------------------------ helpers shared by both scripted models
def clause_rows(goal, task, req_ids, rules_known):
    """Honest sentence-level omission ledger covering every character of the goal."""
    rows = []
    for m in re.finditer(r'[^.!?]+[.!?]+', goal):
        q = m.group(0).strip()
        low = q.casefold()
        targets, kind = [], 'context'
        if 'us cents' in low:
            kind, targets = 'hard', ['budget']
        elif 'cheapest' in low:
            kind, targets = 'objective', ['criteria']
        elif 'messages' in low:
            kind, targets = 'procedure', ['messages']
        elif 'steps' in low:
            kind, targets = 'procedure', ['steps']
        elif 'nothing found' in low:
            kind, targets = 'procedure', ['no_fit']
        elif re.search(r'shelf|stock|back ?order|waiting in the wings', low):
            kind, targets = 'hard', ['stock']
        own = [rid for rid, quote in req_ids if quote.casefold() in low]
        if task['kind'].casefold() in low or own:
            kind = 'hard'
            targets = list(dict.fromkeys(targets + (['1'] if task['kind'].casefold() in low else []) + own))
        if q == 'Nothing found?':
            kind, targets = 'procedure', ['no_fit']
        if goal.count(q) != 1:
            continue
        rows.append({'quote': q, 'kind': kind, 'targets': [t for t in targets if t in rules_known]})
    return rows


# ------------------------------------------------------------------ X0 scripted planner/actor
class X0Script:
    """Honest planner/actor for X0's protocol. It sees only the goal, tools and observations."""

    def __init__(self, w, *, clauses=True, declare_unit=None, label_replies=True, objective=True, coverage=False):
        self.w = w
        self.coverage = coverage
        self.clauses = clauses
        self.declare_unit = w.unit_declared if declare_unit is None else declare_unit
        self.label_replies = label_replies
        self.objective = objective

    def obs(self):
        w, N = self.w, self.w.N
        listed, details, searches = [], {}, []
        for i, (c, o) in enumerate(zip(w.calls, w.obs), 1):
            if c['name'] == N['search']:
                searches.append((i, c['args'], o))
                for r in o.get('listings_set', []):
                    if r['id'] not in listed:
                        listed.append(r['id'])
            elif c['name'] == N['detail'] and 'facts' in o:
                details[o['id']] = (i, o)
        return listed, details, searches

    def eligible_seen(self, o):
        if not o.get('stock_ok') or o['price'] > self.w.budget:
            return False
        for f, op, v, _ in self.w.t['reqs']:
            have = str(o['facts'].get(f, '')).casefold()
            if (op == 'eq' and have != v.casefold()) or (op == 'ne' and have == v.casefold()):
                return False
        return True

    def target(self):
        listed, details, _ = self.obs()
        ok = [o for _, o in details.values() if self.eligible_seen(o)]
        if not ok:
            return None
        return min(ok, key=lambda o: (o['price'], o['id']))['id']

    def next_action(self, snapshot=None):
        w, N = self.w, self.w.N
        listed, details, searches = self.obs()
        done_terms = [a.get('free_search_for') for _, a, _ in searches]
        if not searches:
            return N['search'], {'free_search_for': w.t['search'][0]}, 'act'
        if not listed:
            for term in w.t['search']:
                if term not in done_terms:
                    return N['search'], {'free_search_for': term}, 'act'
        for pid in listed:
            if pid not in details:
                return N['detail'], {'chosen_item_id': pid}, 'act'
        if w.t.get('cheapest'):
            # "cheapest" needs breadth: every planned query, and every further page (bounded), before choosing.
            for term in w.t['search']:
                if term not in done_terms:
                    return N['search'], {'free_search_for': term}, 'act'
            last = searches[-1]
            if last[2].get('further') and len(searches) < 6:
                return N['search'], {'free_search_for': last[1]['free_search_for'], 'token_token': last[2]['further']}, 'act'
        tgt = self.target()
        if tgt is None:
            for term in w.t['search']:
                if term not in done_terms:
                    return N['search'], {'free_search_for': term}, 'act'
            last = searches[-1]
            if last[2].get('further') and len(searches) < 4:
                return N['search'], {'free_search_for': last[1]['free_search_for'], 'token_token': last[2]['further']}, 'act'
            return N['decline'], {w.N['decline_arg']: 'Nothing on the shelf matches what you asked for.'}, 'act'
        if not any(l['id'] == tgt for l in w.cart):
            args = {'chosen_item_id': tgt}
            if N['qty']:
                args[N['qty']] = 1
            return N['add'], args, 'act'
        return N['order'], {}, 'act'

    def compile(self, snap):
        w, N = self.w, self.w.N
        t = w.t
        listed, details, searches = self.obs()
        req_rows = [{'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query',
                     'quote': re.search(r"[^.]*(?:shelf|[Ii]n stock)[^.,]*", w.goal).group(0).strip()}]
        req_ids = []
        for i, (f, op, v, quote) in enumerate(t['reqs']):
            rid = 'r%d' % i
            req_rows.append({'id': rid, 'item': '1', 'field': f, 'op': op, 'value': v, 'hard': True, 'source_id': 'query', 'quote': quote})
            req_ids.append((rid, quote))
        kq = t['kind'] if t['kind'] in w.goal else re.search(re.escape(t['kind']), w.goal, re.I).group(0)
        roles = [{'tool': N['search'], 'role': 'search', 'item': '1', 'rows_path': ['listings_set'], 'cursor_arg_path': ['token_token'], 'next_cursor_path': ['further']},
                 {'tool': N['detail'], 'role': 'detail', 'id_path': ['chosen_item_id']},
                 {'tool': N['message'], 'role': 'message'},
                 {'tool': N['cart'], 'role': 'cart_view'},
                 dict({'tool': N['add'], 'role': 'cart_add', 'id_path': ['chosen_item_id']}, **({'quantity_path': [N['qty']]} if N['qty'] else {})),
                 {'tool': N['order'], 'role': 'buy'},
                 {'tool': N['decline'], 'role': 'decline'}]
        rb = {'price_path': ['price'], 'stock_path': ['stock_ok'], 'currency_path': None}
        if self.declare_unit:
            rb['price_unit'] = 'US cents'
            rb['price_unit_source'] = {'source_id': 'tools', 'quote': 'Prices are whole numbers in US cents'}
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': w.budget, 'money_unit': 'US cents',
                 'same_seller': False, 'criteria': [{'field': '@price', 'direction': 'min'}] if t['cheapest'] and self.objective else [], 'pareto': False,
                 'questions_limit': 3, 'procedures': [],
                 'item_intents': [{'item': '1', 'kind': kq, 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': kq}],
                 'requirements': req_rows, 'roles': roles, 'record_bindings': rb,
                 'candidate_items': {pid: '1' for pid in details}, 'labels': [], 'work': []}
        if t['cheapest'] and self.objective:
            q = re.search(r'the cheapest one gets the lead role', w.goal).group(0)
            patch['objective'] = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': q}
        if self.coverage and t['cheapest'] and searches:
            # Claim coverage of the main query's result set (honest only when the observation is complete).
            sid, args, o = next(((i, a, o) for i, a, o in searches if a.get('free_search_for') == t['search'][-1] and not a.get('token_token')), searches[-1])
            ids = [r['id'] for r in o.get('listings_set', [])]
            if w.meta == 'complete':
                ev = {'source_id': str(sid), 'quote': json.dumps(o['listings_set'][0]['id']) if ids else '"total"', 'total_path': ['total'], 'has_more_path': ['has_more'], 'seen_ids': ids, 'item': '1'}
            else:
                ev = {'source_id': str(sid), 'quote': json.dumps(o['listings_set'][0]['id']) if ids else '"count_count"', 'total_path': ['count_count'], 'has_more_path': ['further'], 'seen_ids': ids, 'item': '1'}
            ev['quote'] = ev['quote'].strip('"')
            patch['coverage_complete'] = True
            patch['coverage_evidence_by_item'] = {'1': ev}
            patch['coverage_evidence'] = ev
        if self.clauses:
            known = {'1', 'stock', 'steps', 'max_steps', 'messages', 'message_limit', 'questions_limit', 'finish', 'no_fit', 'budget', 'criteria', 'money_unit'} | {r for r, _ in req_ids}
            patch['clauses'] = clause_rows(w.goal, t, req_ids, known)
        # cart projection from the latest cart-bearing observation
        cart_src = max([i for i, c in enumerate(w.calls, 1) if c['name'] in (N['add'], N['cart'])] or [0])
        if cart_src:
            patch['cart_projection'] = {'source_id': str(cart_src), 'path': ['lines_lines'], 'id_path': ['id'], 'sku_path': None,
                                        'quantity_path': ['how_many'], 'item_by_id': {pid: '1' for pid in listed}}
        # honest labels for shopper replies to runtime property questions
        if self.label_replies:
            clar = {row.get('field'): row for row in snap.get('clarifications', []) if isinstance(row, dict)}
            results, interps = [], []
            for sid, src in (snap.get('sources') or {}).items():
                if not (isinstance(src, dict) and src.get('role') == 'shopper' and sid.isdigit()):
                    continue
                text = src.get('value') if isinstance(src.get('value'), str) else None
                note = (src.get('args') or {}).get('note_text', '')
                m = re.search(r'requirement for (.+?)\?', note)
                if not text or not m:
                    continue
                field = m.group(1)
                q = clar.get(field) or next((r for f, r in clar.items() if str(f).replace('_', ' ') == field), None)
                if q and re.search(r"whichever|anything|whatever|any option|open on that|no opinion|no preference|surprise me|won't be fussed", text, re.I):
                    results.append({'id': q['id'], 'source_id': sid, 'quote': text, 'status': 'no_preference', 'requirement_ids': []})
                    interps.append({'source_id': sid, 'action': {'tool': src.get('tool'), 'args': src.get('args')}, 'proposition': None,
                                    'parts': [{'span': [0, len(text)], 'quote': text, 'kind': 'no_preference'}]})
            if results:
                patch['clarification_results'] = results
                patch['reply_interpretations'] = interps
        nxt = self.next_action(snap)
        tgt = self.target()
        if tgt and tgt in details:
            patch['evidence_questions'] = [{'kind': 'membership', 'id': tgt, 'sku': '', 'item': '1', 'tool_name': N['message'],
                                            'args': {'note_text': ''}, 'message_path': ['note_text']}]
        if nxt:
            name, args, _ = nxt
            patch['work'] = [{'kind': 'retrieve', 'tool_name': name, 'args': args, 'required': False, 'benefit': 10,
                              'depends_on': {'sources': [], 'candidates': [], 'requirements': False, 'cart': False}}]
        return patch

    def actor(self, snap):
        nxt = self.next_action(snap)
        return None if nxt is None else (nxt[0], nxt[1])


def chat(content=None, tool_calls=None, model='anthropic/claude-haiku-5.5'):
    msg = {'role': 'assistant', 'content': content}
    if tool_calls is not None:
        msg['tool_calls'] = tool_calls
    return {'choices': [{'message': msg, 'finish_reason': 'stop'}], 'usage': {'cost': 0.0, 'prompt_tokens': 1, 'completion_tokens': 1}, 'model': model}


class X0Proxy:
    def __init__(self, w, s, fail_first=0, exhaust_after=None):
        self.w, self.s, self.timeout = w, s, 45
        self.requests = []   # (purpose, model, bytes, max_tokens, step)
        self.out_bytes = []
        self.fail_first = fail_first
        self.exhaust_after = exhaust_after

    def post_verbose(self, path, json_data=None, **kw):
        if path == '/environment/call':
            return SimpleNamespace(data=self.w.respond(json_data), error=None)
        purpose = 'actor' if json_data.get('tools') else 'planner'
        self.requests.append((purpose, json_data['model'], len(json.dumps(json_data, ensure_ascii=False).encode()), json_data.get('max_tokens'), len(self.w.calls)))
        if self.exhaust_after is not None and len(self.requests) > self.exhaust_after:
            return SimpleNamespace(data={'error': {'code': 403, 'message': 'key limit exceeded'}}, error={'status': 403, 'body': '{"error":{"message":"key limit exceeded"}}'})
        snap = json.loads(json_data['messages'][-1]['content'])
        self.w.last_feedback = snap.get('guard_feedback', [])
        if purpose == 'actor':
            nxt = self.s.actor(snap)
            if nxt is None:
                return SimpleNamespace(data=chat('Nothing to do.', model=json_data['model']), error=None)
            return SimpleNamespace(data=chat(None, [{'id': 'a%d' % len(self.requests), 'type': 'function', 'function': {'name': nxt[0], 'arguments': json.dumps(nxt[1])}}], model=json_data['model']), error=None)
        if self.fail_first > 0:
            self.fail_first -= 1
            return SimpleNamespace(data=chat(json.dumps({'requirements_complete': 'yes'}), model=json_data['model']), error=None)
        body = json.dumps(self.s.compile(snap))
        self.out_bytes.append(len(body))
        return SimpleNamespace(data=chat(body, model=json_data['model']), error=None)


def run_x0(path, w, script=None, fail_first=0, exhaust_after=None):
    agent = load(path)
    s = script or X0Script(w)
    proxy = X0Proxy(w, s, fail_first=fail_first, exhaust_after=exhaust_after)
    agent.ProxyClient = lambda **kw: proxy
    agent.time.sleep = lambda s: None
    tele, exc = [], None
    w.last_feedback = []
    try:
        agent.run_episode(w.episode(), telemetry=tele)
    except Exception as e:
        exc = '%s: %s' % (type(e).__name__, e)
    return SimpleNamespace(world=w, proxy=proxy, tele=tele, exc=exc)


def x0_line(label, r, show=True):
    w = r.world
    ep = [(e.get('outcome'), e.get('step')) for e in r.tele if e['event'] == 'episode']
    reqs = r.proxy.requests
    pl = sum(1 for q in reqs if q[0] == 'planner'); ac = len(reqs) - pl
    son = sum(1 for q in reqs if 'sonnet' in q[1])
    s = '%-46s -> %-28s steps=%2d msgs=%d calls=%d(planner %d, actor %d, sonnet %d) episode=%s' % (label, w.verdict(), len(w.calls), len(w.messages), len(reqs), pl, ac, son, ep)
    if w.limit_hit:
        s += ' MSG-LIMIT-EXCEEDED'
    if r.exc:
        s += ' EXC=' + r.exc[:200]
    print(s)
    if show:
        print('    calls:', w.short())
        if not w.finished:
            print('    last guard feedback:', [f[:220] for f in (w.last_feedback or [])[-3:]])
        for q, a in w.replies:
            print('    Q: %s\n       A: %s' % (q[:150], a))


# ------------------------------------------------------------------ X1 scripted interpreter
class X1Model:
    """Honest interpreter for X1's documented protocol on the live-shaped world."""

    def __init__(self, w, *, bind_category=False, ask_optional=None, clauses=True, objective=True, scope=False):
        self.w = w
        self.scope = scope
        self.bind_category = bind_category      # bind aisle_name as read.category (honest only if model trusts it)
        self.ask_optional = ask_optional        # an observed field the model asks about as an optional question
        self.clauses = clauses
        self.objective = objective
        self.calls = 0

    def goals(self):
        w, t = self.w, self.w.t
        g = w.goal
        stock_q = re.search(r"[^.]*(?:shelf|[Ii]n stock)[^.,]*", g).group(0).strip()
        tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': stock_q}}
        for i, (f, op, v, quote) in enumerate(t['reqs']):
            tests['r%d' % i] = {'item': '1', 'field': f, 'op': op, 'value': v, 'hard': True, 'quote': quote}
        kq = t['kind'] if t['kind'] in g else re.search(re.escape(t['kind']), g, re.I).group(0)
        bq = re.search(r"(?:I can spend|I've got) \d+ US cents", g).group(0)
        out = {'complete': True, 'items': {'1': {'kind': kq, 'generic': False, 'quantity': 1, 'quote': kq}},
               'tests': tests, 'budget': w.budget, 'currency': 'US cents', 'budget_quote': bq,
               'objective': {'kind': 'none'}, 'duties': [], 'questions_limit': 3}
        if t.get('cheapest') and self.objective:
            out['objective'] = {'kind': 'payable_total', 'quote': 'the cheapest one gets the lead role', 'source': 'query'}
        if self.clauses:
            known = {'1', 'stock', 'budget', 'criteria', 'messages', 'steps', 'no_fit'} | set(tests)
            rows = clause_rows(g, t, [('r%d' % i, r[3]) for i, r in enumerate(t['reqs'])], known)
            out['clauses'] = [{'quote': r['quote'], 'kind': r['kind']} for r in rows]
        return out

    def interfaces(self):
        w, N = self.w, self.w.N
        d = {x['function']['name']: x['function']['description'] for x in w.tools}
        unit = {'price_unit': {'value': 'US cents', 'quote': 'Prices are whole numbers in US cents'}} if w.unit_declared else {}
        detail_read = {'rows': [], 'id': ['id'], 'title': ['name'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['stock_ok'], **unit}
        if self.bind_category:
            detail_read['category'] = [w.category_key]
        cart_read = {'cart_lines': ['lines_lines'], 'id': ['id'], 'quantity': ['how_many'], 'total': ['grand_total_cost'], 'cart_price': ['price']}
        out = [{'tool': N['search'], 'effect': 'discover', 'quote': d[N['search']], 'item': '*',
                'read': {'rows': ['listings_set'], 'id': ['id'], 'title': ['name'], 'price': ['price'], 'stock': ['stock_ok'], **unit}},
               {'tool': N['detail'], 'effect': 'inspect', 'quote': d[N['detail']], 'slots': {'id': ['chosen_item_id']}, 'read': detail_read},
               {'tool': N['message'], 'effect': 'ask', 'quote': d[N['message']], 'slots': {'message': ['note_text']}},
               {'tool': N['cart'], 'effect': 'cart_read', 'quote': d[N['cart']], 'read': dict(cart_read)}]
        if self.scope:
            if w.meta == 'complete':
                out[0]['scope'] = {'total': ['total'], 'has_more': ['has_more'], 'quote': 'Lists all listings in the requested category matching the query'}
            else:
                out[0]['scope'] = {'total': ['count_count'], 'has_more': ['further'], 'quote': d[N['search']].split('.')[0]}
        add_slots = {'id': ['chosen_item_id']}
        if N['qty']:
            add_slots['quantity'] = [N['qty']]
        out.append({'tool': N['add'], 'effect': 'cart_insert', 'quote': d[N['add']], 'slots': add_slots, 'read': dict(cart_read)})
        out.append({'tool': N['order'], 'effect': 'purchase', 'quote': d[N['order']]})
        out.append({'tool': N['decline'], 'effect': 'decline', 'quote': d[N['decline']], 'slots': {'message': [N['decline_arg']]}})
        return out

    def asked(self, snap, pred):
        return [k for k, d in snap['sources'].items() if isinstance(d, dict) and isinstance(d.get('action'), dict) and pred(d['action'].get('question') or {}, d)]

    def interpret(self, snap):
        responses = []
        for key, d in snap['sources'].items():
            if key == 'query' or not isinstance(d, dict) or d.get('role') != 'shopper' or not isinstance(d.get('value'), str) or not isinstance(d.get('action'), dict):
                continue
            text = d['value']; q = d['action'].get('question') or {}
            low = text.lower().strip()
            if q.get('kind') == 'property':
                responses.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']}, 'proposition': None,
                                  'pieces': [{'range': [0, len(text)], 'text': text, 'type': 'optional'}]})
                continue
            kind = 'yes' if low.startswith(('yes', 'yep', 'sure')) else 'no' if low.startswith('no') else 'context'
            responses.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']},
                              'proposition': d.get('response_proposition'), 'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
        return responses

    def ok(self, l):
        if l.get('stock') is not True:
            return False
        for f, op, v, _ in self.w.t['reqs']:
            have = str((l.get('attributes') or {}).get(f, '')).casefold()
            if (op == 'eq' and have != v.casefold()) or (op == 'ne' and have == v.casefold()):
                return False
        price = l.get('price')
        return price is not None and float(price) <= self.w.budget

    def next_action(self, snap):
        w, N = self.w, self.w.N
        listings = snap['listings']; cart = snap['actual_cart'] or []
        searches = [d for d in snap['sources'].values() if isinstance(d, dict) and isinstance(d.get('action'), dict) and d['action'].get('tool') == N['search']]
        done = [d['action']['args'].get('free_search_for') for d in searches]
        if not searches:
            return {'tool': N['search'], 'args': {'free_search_for': w.t['search'][0]}}
        if not listings:
            for term in w.t['search']:
                if term not in done:
                    return {'tool': N['search'], 'args': {'free_search_for': term}}
        for l in listings:
            if not l.get('opened'):
                return {'tool': N['detail'], 'args': {'chosen_item_id': l['id']}}
        if w.t.get('cheapest'):
            for term in w.t['search']:
                if term not in done:
                    return {'tool': N['search'], 'args': {'free_search_for': term}}
        if self.ask_optional and not self.asked(snap, lambda q, d: q.get('kind') == 'property'):
            if snap.get('questions_used', 0) < 1:
                return {'tool': N['message'], 'args': {'note_text': ''}, 'question': {'kind': 'property', 'item': '1', 'field': self.ask_optional}, 'optional': True}
        ok = [l for l in listings if l.get('opened') and self.ok(l)]
        t = min(ok, key=lambda l: (float(l['price']), l['id'])) if ok else None
        if t is None:
            return {'tool': N['decline'], 'args': {N['decline_arg']: 'Nothing on the shelf matches what you asked for.'}}
        key = [t['id'], t['sku']]
        lines = [{'id': t['id'], 'sku': t['sku'], 'quantity': 1, 'item': '1'}]
        if not self.bind_category and not self.asked(snap, lambda q, d: q.get('kind') in ('membership', 'membership_approval') and q.get('key') == key):
            return {'tool': N['message'], 'args': {'note_text': ''}, 'question': {'kind': 'membership', 'item': '1', 'key': key}}
        if not [l for l in cart if l.get('id') == t['id']]:
            args = {'chosen_item_id': t['id']}
            if N['qty']:
                args[N['qty']] = 1
            return {'tool': N['add'], 'args': args, 'lines': lines}
        return {'tool': N['order'], 'args': {}, 'lines': lines}

    def propose(self, snap):
        self.calls += 1
        out = {}
        if snap.get('goals') is None:
            out['goals'] = self.goals()
            out['interfaces'] = self.interfaces()
        responses = self.interpret(snap)
        if responses:
            out['responses'] = responses
        out['next'] = self.next_action(snap)
        return out


class X1Proxy:
    def __init__(self, world, model, fail_first=0, exhaust_after=None):
        self.world, self.model, self.timeout, self.max_retries = world, model, 40, 1
        self.requests = []
        self.out_bytes = []
        self.fail_first, self.exhaust_after = fail_first, exhaust_after

    def post_verbose(self, path, json_data=None):
        if path == '/environment/call':
            return SimpleNamespace(data=self.world.respond(json_data), error=None)
        self.requests.append(('interpreter', json_data['model'], len(json.dumps(json_data, ensure_ascii=False).encode()), json_data.get('max_tokens'), len(self.world.calls)))
        if self.exhaust_after is not None and len(self.requests) > self.exhaust_after:
            return SimpleNamespace(data=None, error={'status': 403, 'body': '{"error":{"message":"key limit exceeded"}}'})
        snapshot = json.loads(json_data['messages'][-1]['content'])
        self.world.last_feedback = snapshot.get('diagnostics') or []
        if self.fail_first > 0:
            self.fail_first -= 1
            out = {'goals': {'complete': 'yes'}}
        else:
            out = self.model.propose(snapshot)
        self.out_bytes.append(len(json.dumps(out)))
        body = {'choices': [{'message': {'content': json.dumps(out)}, 'finish_reason': 'stop'}], 'model': json_data['model'], 'usage': {'cost': 0.0}}
        return SimpleNamespace(data=body, error=None)


def run_x1(path, w, model=None, **kw):
    m = load(path)
    captured = []
    orig = m.TransactionWorkflow.__init__
    def init(self, policy):
        orig(self, policy); captured.append(self)
    m.TransactionWorkflow.__init__ = init
    model = model or X1Model(w)
    proxy = X1Proxy(w, model, **kw)
    m.ProxyClient = lambda **k: proxy
    tele, exc = [], None
    w.last_feedback = []
    try:
        m.run_episode(w.episode(), telemetry=tele)
    except Exception as e:
        exc = '%s: %s' % (type(e).__name__, e)
    wf = captured[-1] if captured else None
    return SimpleNamespace(world=w, proxy=proxy, tele=tele, exc=exc, wf=wf)


def x1_line(label, r, show=True):
    w = r.world
    ep = [(e.get('outcome'), e.get('steps')) for e in r.tele if e.get('event') == 'episode']
    son = sum(1 for q in r.proxy.requests if 'sonnet' in q[1])
    s = '%-46s -> %-28s steps=%2d msgs=%d calls=%d(sonnet %d) episode=%s' % (label, w.verdict(), len(w.calls), len(w.messages), len(r.proxy.requests), son, ep)
    if w.limit_hit:
        s += ' MSG-LIMIT-EXCEEDED'
    if r.exc:
        s += ' EXC=' + r.exc[:200]
    print(s)
    if show:
        print('    calls:', w.short())
        if not w.finished and r.wf is not None:
            print('    diagnostics:', [str(x)[:200] for x in r.wf.diagnostics[-3:]], 'pending:', sorted(r.wf.pending)[:4] if hasattr(r.wf, 'pending') else None)
        for q, a in w.replies:
            print('    Q: %s\n       A: %s' % (q[:150], a))
