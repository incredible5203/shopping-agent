"""Anthony r16 live-shaped harness for the MULTI pair (submitted M0 v19, current M0 v19, current M1 v17).

World    : reconstructed from the released `win`/`mind` traces: find_goods(free_search_for, token_token) ->
           {count_count, further, listings_set:[{id,name,brand,aisle_name,about_text,price,stock_ok}]} (top-4,
           AND keyword match, `further` paging token); detail_product(chosen_item_id) -> flat {id,name,brand,
           aisle_name,about_text,facts,price,stock_ok}; contact_customer(note_text) -> {value};
           trolley_contents() -> {grand_total_cost, lines_lines}. Integer prices, no currency field.
           GUESSED (never seen live): add-to-trolley, order and decline tool names/args/descriptions; these are
           parameterised by ADD/ORDER/DECLINE variants below.
Model    : honest scripted outputs. compile = a contract for the actual tools quoting the real goal verbatim, built
           from each engine's documented schema; repair = same contract (+ money_uncertainty only when the engine's
           monetary_diagnostic asks for exactly that). relate = membership by aisle + exact facts labels.
Runner   : Wesley's round-7 h7.run (fake clock, ProxyClient monkeypatch, watchdog). Read-only use of the repo.
"""
import copy
import json
import os
import re
import sys

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
ROOT = '/work/_tensor/oro/private/oro'
os.environ.setdefault('ORO_PRIVATE_ROOT', ROOT)
sys.path.insert(0, ROOT + '/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7 as h  # noqa: E402

SUB = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'submitted', '02_multi_optimizer.agent.py')
M0 = ROOT + '/miners/02_multi_optimizer/agent.py'
M1 = ROOT + '/miners/02_multi_optimizer/agent_v1.py'
ENGINES = [('subM0', SUB), ('curM0', M0), ('curM1', M1)]
PROBLEMS = ROOT + '/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/win/problems.json'
TASKS = {t['task_id']: t['goal_text'] for t in json.load(open(PROBLEMS))['response']['qualifying_tasks']}

# ------------------------------------------------------------------ tools
SEARCH_DESC = {'plain': 'Look up goods in the shop by free text. Returns a few listings at a time.',
               'cents': 'Look up goods in the shop by free text. Returns a few listings at a time. Prices are in US cents.'}
ADD = {  # guessed add variants: (args, description template); {w} = trolley|cart wording
    'qty': ({'chosen_item_id': {'type': 'string'}, 'how_many': {'type': 'integer', 'minimum': 1}}, ['chosen_item_id', 'how_many'], 'Put a product into the {w}.'),
    'noqty': ({'chosen_item_id': {'type': 'string'}}, ['chosen_item_id'], 'Put a product into the {w}.'),
    'unit': ({'chosen_item_id': {'type': 'string'}}, ['chosen_item_id'], 'Put one unit of a product into the {w}.'),
    'variant': ({'chosen_item_id': {'type': 'string'}}, ['chosen_item_id'], 'Add a specific variant to the {w}.'),
}
ORDER = {  # guessed order variants
    'checkout': ({}, [], 'Place the order for everything in the {w}. Ends the session.'),
    'byid': ({'chosen_item_id': {'type': 'string'}}, ['chosen_item_id'], 'Place the order for a product in the {w}. Ends the session.'),
}
DECLINE = {
    'none': None,
    'tool': ({'note_text': {'type': 'string'}}, ['note_text'], 'Tell the shopper that nothing suitable was found. Ends the session.'),
}


def fn(name, desc, props, req):
    return {'type': 'function', 'function': {'name': name, 'description': desc, 'parameters': {'type': 'object', 'properties': copy.deepcopy(props), 'required': list(req)}}}


def make_tools(add='qty', order='checkout', decline='none', search='plain', word='trolley'):
    cents = ' Prices are in US cents.' if search == 'cents' else ''
    tools = [fn('find_goods', SEARCH_DESC[search], {'free_search_for': {'type': 'string'}, 'token_token': {'type': 'string'}}, ['free_search_for']),
             fn('detail_product', 'Open one product and read its full facts.' + cents, {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']),
             fn('contact_customer', 'Send a short note to the shopper and read their answer.', {'note_text': {'type': 'string'}}, ['note_text']),
             fn('trolley_contents', f'Show what is currently in the {word}.', {}, [])]
    props, req, desc = ADD[add]
    tools.append(fn('put_in_trolley', desc.format(w=word), props, req))
    props, req, desc = ORDER[order]
    tools.append(fn('seal_order', desc.format(w=word), props, req))
    if DECLINE[decline]:
        props, req, desc = DECLINE[decline]
        tools.append(fn('nothing_suits', desc, props, req))
    return tools


def P(pid, name, aisle, price, stock=True, about='', brand='Brandx', **facts):
    return {'id': pid, 'name': name, 'brand': brand, 'aisle_name': aisle, 'about_text': about, 'price': price, 'stock_ok': stock,
            'facts': {k.replace('_', ' '): v for k, v in facts.items()}}


def stem(w):
    return w[:-1] if len(w) > 3 and w.endswith('s') else w


# ------------------------------------------------------------------ world
class LiveWorld:
    def __init__(self, query, products, *, tools, max_steps=38, page=4, msg_limit=3, shopper=None):
        self.query, self.products, self.tools = query, copy.deepcopy(products), tools
        self.names = {t['function']['name']: t['function'] for t in tools}
        self.max_steps, self.page, self.msg_limit = max_steps, page, msg_limit
        self.shopper = shopper or (lambda text, w: ("I'm open on that, so pick from whatever's on the shelf.", {'kind': 'no_pref'}))
        self.calls, self.results, self.envelopes = [], [], []
        self.finished = False
        self.messages, self.replies, self.meanings = [], [], []
        self.trolley, self.orders, self.declined, self.violations = [], [], None, []

    def episode(self):
        pv = {'query': self.query, 'max_steps': self.max_steps, 'finished': False, 'tools': copy.deepcopy(self.tools)}
        return {'environment': {'binding': {'session_id': 'anthony-r16'}, 'policy_view': pv}}

    def find(self, pid):
        return next((p for p in self.products if p['id'] == pid), None)

    def row(self, p):
        return {'about_text': p['about_text'], 'aisle_name': p['aisle_name'], 'brand': p['brand'], 'id': p['id'], 'name': p['name'], 'price': p['price'], 'stock_ok': p['stock_ok']}

    def lines(self):
        return [{'id': l['id'], 'name': self.find(l['id'])['name'], 'price': self.find(l['id'])['price'], 'how_many': l['n']} for l in self.trolley]

    def trolley_obs(self):
        lines = self.lines()
        return {'grand_total_cost': sum(l['price'] * l['how_many'] for l in lines), 'lines_lines': lines}

    def meaning_for(self, text):
        for r, m in reversed(list(zip(self.replies, self.meanings))):
            if r == text:
                return m
        return {}

    def handle(self, name, a):
        if name == 'find_goods':
            words = [stem(w) for w in re.findall(r'\w+', str(a.get('free_search_for', '')).casefold())]
            hits = []
            for p in self.products:
                text = {stem(w) for w in re.findall(r'\w+', (p['name'] + ' ' + p['aisle_name'] + ' ' + p['about_text'] + ' ' + p['brand']).casefold())}
                if words and all(w in text for w in words):
                    hits.append(p)
            tok = a.get('token_token')
            start = int(tok[3:]) if isinstance(tok, str) and tok.startswith('tok') and tok[3:].isdigit() else 0
            rows = [self.row(p) for p in hits[start:start + self.page]]
            nxt = start + self.page
            return {'count_count': len(hits), 'further': f'tok{nxt}' if nxt < len(hits) else None, 'listings_set': rows}
        if name == 'detail_product':
            p = self.find(a.get('chosen_item_id'))
            if not p:
                return {'error': 'unknown item'}
            return {**self.row(p), 'facts': copy.deepcopy(p['facts'])}
        if name == 'contact_customer':
            text = a.get('note_text')
            if len(self.messages) >= self.msg_limit:
                self.violations.append('message over limit')
            self.messages.append(text)
            reply, meaning = self.shopper(text, self)
            self.replies.append(reply)
            self.meanings.append(meaning)
            return {'value': reply}
        if name == 'trolley_contents':
            return self.trolley_obs()
        if name == 'put_in_trolley':
            p = self.find(a.get('chosen_item_id'))
            if not p:
                return {'error': 'unknown item'}
            n = a.get('how_many', 1)
            line = next((l for l in self.trolley if l['id'] == p['id']), None)
            if line:
                line['n'] += n
            else:
                self.trolley.append({'id': p['id'], 'n': n})
            return self.trolley_obs()
        if name == 'seal_order':
            if 'chosen_item_id' in self.names['seal_order']['parameters']['properties']:
                pid = a.get('chosen_item_id')
                if not any(l['id'] == pid for l in self.trolley):
                    self.violations.append('ordered item not in trolley')
                order = [l for l in self.lines() if l['id'] == pid] or [{'id': pid, 'price': (self.find(pid) or {}).get('price'), 'how_many': 1}]
            else:
                if not self.trolley:
                    return {'error': 'trolley is empty'}
                order = self.lines()
            self.orders.append(order)
            self.finished = True
            return {'placed': True, 'lines_lines': order}
        if name == 'nothing_suits':
            self.declined = a.get('note_text')
            self.finished = True
            return {'value': 'noted'}
        return {'error': 'unknown tool'}

    def respond(self, envelope):
        step = envelope['step']
        if step <= len(self.envelopes):
            if envelope == self.envelopes[step - 1]:
                return {**copy.deepcopy(self.results[step - 1]), 'replayed': True}
            return {'observation': {'error': 'step mismatch'}, 'finished': self.finished, 'step': len(self.envelopes) + 1, 'replayed': False}
        if self.finished:
            self.violations.append('call after finish')
        self.envelopes.append(copy.deepcopy(envelope))
        action = envelope['action']
        self.calls.append(copy.deepcopy(action))
        tool = self.names.get(action['name'])
        args = action.get('args') or {}
        if step > self.max_steps:
            obs = {'error': 'step limit reached'}
            self.finished = True
        elif tool is None:
            obs = {'error': 'unknown tool'}
        elif any(r not in args for r in tool['parameters'].get('required', [])):
            obs = {'error': 'missing required argument'}
        else:
            obs = self.handle(action['name'], args)
        result = {'observation': obs, 'finished': self.finished, 'step': step, 'replayed': False}
        self.results.append(copy.deepcopy(result))
        return result

    @property
    def purchases(self):
        return self.orders


# ------------------------------------------------------------------ goals (real live goal text, verbatim)
def q(task):
    return TASKS[task]


GOALS = {
    # key: task, item kind/quote, predicates, budget quote/value, objective, catalogue
    'cola_halal_cheapest': dict(task='t-108fbf1075', kind='cola', iq="I'd like a cola", search='cola',
        preds=[('dietary need', 'eq', 'halal', "it's got to be halal, as far as dietary needs go")],
        bq="I can spend 450 US cents, not a cent over, so that's where the curtain falls on the price", bv=450,
        stock="Only what's on the shelf, thanks, no understudies waiting in the wings", cheapest=True),
    'cola_single_live': dict(task='t-3254025544', kind='cola', iq='I want a cola', search='cola',
        preds=[('pack type', 'eq', 'single pack', "it's the single pack type I want: one can or one bottle, not a multipack")],
        bq="I can spend 126 US cents on it, not a cent over, so anything priced above that is off the programme", bv=126,
        stock="Only show me what's actually on the shelf, nothing that's out of stock or on back order", cheapest=False),
    'dining_solid_live': dict(task='t-6d9462687c', kind='dining room set', iq='I want something from dining room sets', search='dining room set',
        preds=[('table base', 'eq', 'solid', 'where the table base is solid')],
        bq='I can spend 2200 US cents, not a cent over', bv=2200,
        stock="Only what's on the shelf, thanks, nothing that has to be ordered in or waited on", cheapest=False),
    'lollipop_ivegot': dict(task='t-43bc201724', kind='lollipops & hard candy', iq='I want something from the lollipops & hard candy range', search='lollipop',
        preds=[('packaging type', 'eq', 'jar', 'the packaging type should be a jar')],
        bq="I've got 167 US cents to spend, and that's the ceiling, not a cent over", bv=167,
        stock="Only show me what's actually on the shelf, nothing that's sold out or on back order", cheapest=False),
    'router_cheapest_excl': dict(task='t-58da11237f', kind='router', iq="It's a router I want", search='router',
        preds=[('input voltage', 'eq', '5v', "the input voltage's got to read 5v"), ('plug type', 'ne', '2 pin', 'Cross off anything with plug type 2 pin')],
        bq="I can spend 1500 US cents, and that's the ceiling, not a cent over", bv=1500,
        stock="Only what's actually on the shelf, nothing that's out of stock or on backorder", cheapest=True),
    'shirt_plain': dict(task='t-9bcd8e8a37', kind='shirt', iq="I'm after a shirt", search='shirt',
        preds=[('material', 'eq', 'polyester', "it's got to be polyester, that's the fabric I want")],
        bq='I can spend 405 US cents, and not a cent over that', bv=405,
        stock="Only what's actually on the shelf, I don't want anything that's still waiting in the wings", cheapest=False),
    'cola_sugarfree_ivegot': dict(task='t-6fd2a792df', kind='cola', iq='I need a sugar free cola', search='cola',
        preds=[('dietary need', 'eq', 'sugar free', 'the dietary need on it is sugar free')],
        bq="I've got 310 US cents to spend, and not a cent over that", bv=310,
        stock="Only show me what's on the shelf right now, nothing that's still waiting in the wings", cheapest=False),
    'sneaker_excl': dict(task='t-56b3551396', kind="men's sneakers", iq="I'd like to see men's sneakers in the walking shoes style", search='sneaker',
        preds=[('style', 'eq', 'walking shoes', 'in the walking shoes style'), ('color', 'ne', 'black', 'Cross off anything with color black')],
        bq='I can spend 2500 US cents on them, not a cent over', bv=2500,
        stock='Only pairs that are on the shelf now, nothing on back order', cheapest=False),
}

QL_QUOTE = 'Total of 3 messages from your side, no more'
CHEAP_QUOTE = 'Among those that fit, the cheapest one gets the lead role'


def catalogue(g):
    """Six products in the aisle: two fail a hard predicate, one is over budget, one is out of stock, two fit.
    The cheapest fitting product is on page 2 (search returns top-4)."""
    spec = GOALS[g]
    kind, bv = spec['kind'], spec['bv']
    aisle = kind.title()
    good = {f: v for f, op, v, _ in spec['preds'] if op == 'eq'}
    bad_eq = {f: ('other' if op == 'eq' else v) for f, op, v, _ in spec['preds']}
    excl = {f: v for f, op, v, _ in spec['preds'] if op == 'ne'}
    ok_facts = {**good, **{f: 'other' for f in excl}}
    name = lambda n: f'{kind} {n}'  # noqa: E731
    cat = [P('p-a1', name('Alpha'), aisle, int(bv * 0.40), True, **bad_eq),
           P('p-a2', name('Bravo'), aisle, int(bv * 0.80), True, **ok_facts),
           P('p-a3', name('Charlie'), aisle, int(bv * 1.50), True, **ok_facts),
           P('p-a4', name('Delta'), aisle, int(bv * 0.30), False, **ok_facts),
           P('p-a5', name('Echo'), aisle, int(bv * 0.50), True, **ok_facts),
           P('p-a6', name('Foxtrot'), aisle, int(bv * 0.20), True, **bad_eq)]
    return cat


# ------------------------------------------------------------------ honest compile contracts
def actions(tools, kind, *, unit_cents=False, scope=False, cart='membership'):
    names = {t['function']['name']: t['function'] for t in tools}
    rec = {'rows': ['listings_set'], 'id': ['id'], 'title': ['name'], 'category': ['aisle_name'], 'price': ['price'], 'stock': ['stock_ok']}
    if unit_cents:
        rec.update(unit_literal='US cents', unit_quote='Prices are in US cents.')
    search = {'role': 'search', 'tool': 'find_goods', 'args': {'free_search_for': kind}, 'item': '1', 'records': rec}
    if scope:
        search['scope'] = {'description_quote': '', 'total': ['count_count'], 'next': ['further'], 'cursor_arg': ['token_token']}
    drec = {'rows': [], 'id': ['id'], 'title': ['name'], 'category': ['aisle_name'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['stock_ok']}
    if unit_cents:
        drec.update(unit_literal='US cents', unit_quote='Prices are in US cents.')
    out = [search,
           {'role': 'detail', 'tool': 'detail_product', 'args': {}, 'slots': {'id': ['chosen_item_id']}, 'records': drec},
           {'role': 'message', 'tool': 'contact_customer', 'args': {}, 'slots': {'message': ['note_text']}}]
    cv = {'role': 'cart_view', 'tool': 'trolley_contents', 'args': {}, 'cart': {'rows': ['lines_lines'], 'id': ['id'], 'quantity': ['how_many']}}
    add = names['put_in_trolley']
    addq = 'how_many' in add['parameters']['properties']
    a = {'role': 'cart_add', 'tool': 'put_in_trolley', 'args': {}, 'slots': {'id': ['chosen_item_id']}}
    if addq:
        a['slots']['quantity'] = ['how_many']
    elif cart == 'membership':  # documented quantity-less exact-membership contract, quoting the cart-view description
        cv['cart'] = {'rows': ['lines_lines'], 'id': ['id'], 'mode': 'variant_membership', 'quote': names['trolley_contents']['description']}
    elif cart == 'none':
        cv.pop('cart')
    out += [a, cv]
    order = names['seal_order']
    if 'chosen_item_id' in order['parameters']['properties']:
        out.append({'role': 'purchase', 'tool': 'seal_order', 'args': {}, 'slots': {'id': ['chosen_item_id']}})
    else:
        out.append({'role': 'purchase', 'tool': 'seal_order', 'args': {}, 'slots': {}})
    if 'nothing_suits' in names:
        out.append({'role': 'decline', 'tool': 'nothing_suits', 'args': {'note_text': 'Nothing on the shelf fits your request.'}, 'slots': {}})
    return out


def contract(g, tools, *, budget_quote=None, budget_value=None, query=None, unit_cents=False, cheapest=None, stock=True, scope=False, cart='membership'):
    spec = GOALS[g]
    query = query or q(spec['task'])
    bq = budget_quote or spec['bq']
    for s in [spec['iq'], bq, QL_QUOTE, spec['stock']] + [p[3] for p in spec['preds']]:
        assert s in query, (g, s)
    preds = [{'key': f'p{i}', 'item': '1', 'field': f, 'op': op, 'value': v, 'unit': '', 'hard': True, 'quote': qt} for i, (f, op, v, qt) in enumerate(spec['preds'])]
    if stock:
        preds.append({'key': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'unit': '', 'hard': True, 'quote': spec['stock']})
    cheap = spec['cheapest'] if cheapest is None else cheapest
    obj = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': CHEAP_QUOTE} if cheap else {'mode': 'none', 'scope': 'item', 'criteria': []}
    return {'complete': True, 'unresolved': [],
            'items': [{'key': '1', 'kind': spec['kind'], 'quote': spec['iq'], 'quantity': 1, 'generic': False, 'qualifiers': {}}],
            'predicates': preds,
            'budget': {'value': budget_value or spec['bv'], 'unit': 'US cents', 'quote': bq, 'strict': False},
            'same_seller': None,
            'question_limit': {'value': 3, 'quote': QL_QUOTE},
            'objective': obj, 'duties': [], 'clarifications': [], 'requires_quote': False, 'requires_cart': True,
            'actions': actions(tools, spec['search'], unit_cents=unit_cents, scope=scope, cart=cart)}


def compiler(base, *, money_repair=True):
    """Honest compiler: returns the same contract; if (and only if) the engine's repair carries a
    monetary_diagnostic asking for money_uncertainty, adds exactly {quote: the budget clause}."""
    def compile_fn(context):
        c = copy.deepcopy(base)
        rep = context.get('repair') or {}
        if money_repair and (rep.get('monetary_diagnostic') or rep.get('spending_diagnostic')):
            c['money_uncertainty'] = {'quote': base['budget']['quote']}
        return c
    return compile_fn


# ------------------------------------------------------------------ honest relate / interpret
def make_relate(w):
    def relate(context, world):
        obs = context.get('observation')
        src = str(context.get('source'))
        out = {'meanings': [], 'values': [], 'bindings': []}
        req = context.get('record_binding_request')
        if isinstance(req, dict):  # honest repair: map only the missing routes to the actual live keys
            live = {'rows': ['listings_set'] if req.get('role') == 'search' else [], 'id': ['id'], 'title': ['name'],
                    'price': ['price'], 'stock': ['stock_ok'], 'category': ['aisle_name'], 'attributes': ['facts']}
            recs = copy.deepcopy(req.get('records') or {})
            for route in req.get('missing', []):
                if len(route) == 1 and route[0] in live:
                    recs[route[0]] = live[route[0]]
            out['record_binding'] = {'source': src, 'tool': req.get('tool'), 'role': req.get('role'), 'records': recs}
            if req.get('role') == 'search':
                return out
        if not isinstance(obs, dict) or obs.get('id') is None:
            return out
        p = world.find(obs['id'])
        if p is None:
            return out
        for key, it in (context.get('items') or {}).items():
            norm = lambda t: ' '.join(stem(x) for x in re.findall(r"[\w']+", str(t).casefold()))  # noqa: E731
            member = norm(it.get('kind', '')) == norm(p['aisle_name'])
            out['meanings'].append({'item': key, 'id': p['id'], 'sku': '', 'member': member, 'source': src, 'quote': p['name']})
        for rule in (context.get('predicates') or {}).values():
            f = rule.get('field')
            actual = p['facts'].get(f)
            if not isinstance(actual, str) or not isinstance(rule.get('value'), str):
                continue
            same = actual.casefold() == rule['value'].casefold()
            out['values'].append({'item': str(rule.get('item')), 'id': p['id'], 'sku': '', 'field': f, 'actual': actual,
                                  'expected': rule['value'], 'relation': 'equal' if same else 'different', 'source': src, 'quote': actual})
        return out
    return relate


def make_interpret(engine, w):
    def interpret(question, kind, reply):
        text = h.reply_text(reply)
        m = w.meaning_for(text)
        k = m.get('kind')
        out = {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': []}
        if kind == 'preference':
            out['clarification'] = {'status': 'no_preference', 'quote': text} if k == 'no_pref' else {'status': 'unknown', 'quote': text}
            out['clauses'] = [{'kind': 'answer', 'quote': text, 'targets': []}]
            return out
        vote = 'yes' if k == 'yes' else 'no' if k == 'no' else 'unknown'
        out['reply']['answer'] = vote
        return out
    return interpret


class LiveProxy(h.Proxy):
    def model_output(self, payload):
        purpose = self.purpose(payload)
        context = json.loads(payload['messages'][-1]['content'])
        if purpose == 'compile':
            self.repairs = getattr(self, 'repairs', [])
            if context.get('repair'):
                self.repairs.append(context['repair'])
            return self.compiled(context) if callable(self.compiled) else copy.deepcopy(self.compiled)
        return super().model_output(payload)


h.Proxy = LiveProxy


def run(engine, w, compiled, watchdog=60, **kw):
    kw.setdefault('relate', make_relate(w))
    kw.setdefault('interpret', make_interpret(engine, w))
    return h.run(engine, w, compiled, fake_clock=True, watchdog=watchdog, **kw)


# ------------------------------------------------------------------ reporting
def stops(r):
    return [e.get('reason') or e.get('reason_code') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'question_blocked', 'episode')]


def outcome(w):
    if w.orders:
        return 'BUY ' + '+'.join(f"{l['id']}x{l['how_many']}@{l['price']}" for l in w.orders[-1])
    if w.declined is not None:
        return 'DECLINE'
    return 'NOFINISH'


def short(w):
    out = []
    for c in w.calls:
        a = c.get('args') or {}
        tag = a.get('chosen_item_id') or a.get('free_search_for') or (a.get('note_text') or '')[:20]
        if a.get('token_token'):
            tag = f"{tag}#{a['token_token']}"
        out.append(f"{c['name']}({tag})" if tag else c['name'])
    return ' '.join(out)


def repairs(r):
    return [(x.get('error_class'), x.get('detail'), bool(x.get('monetary_diagnostic') or x.get('spending_diagnostic'))) for x in getattr(r.proxy, 'repairs', [])]


def compiles(r):
    return sum(1 for p in r.proxy.purposes if p == 'compile')


def line(label, r, extra=''):
    w = r.world
    print(f"{label} | {outcome(w)} | steps={len(w.calls)} msgs={len(w.messages)} infer={len(r.proxy.requests)} compiles={compiles(r)} "
          f"stop={stops(r)[-2:]} esc={r.error} hung={r.hung} viol={w.violations} | {short(w)[:260]} {extra}", flush=True)
    for rep in repairs(r):
        print(f"      repair: {rep}", flush=True)


# ------------------------------------------------------------------ honest representation variants of the universal clauses
STEP_RE = re.compile(r'Wrap up inside \d+ steps, otherwise it doesn.t count\.')
NOTHING = 'Nothing found? Just say so, and don\'t offer a substitute.'


def clause_ledger(c, query, engine, *, step_kind='procedure', nothing_kind='procedure'):
    """Sentence-level clause ledger with exact spans; universal clauses labelled per the engine's own targets."""
    rows = []
    for m in re.finditer(r'[^.!?]+[.!?]', query):
        quote = m.group(0).strip()
        start = query.index(quote, m.start())
        targets, kind = [], 'context'
        for p in c['predicates']:
            if p['quote'] in quote:
                targets.append(p['key'])
                kind = 'condition'
        for it in c['items']:
            if it['quote'] in quote:
                targets.append(it['key'])
                kind = 'item' if kind == 'context' else kind
        if c.get('budget') and c['budget']['quote'] in quote:
            targets.append('budget'); kind = 'condition'
        if c.get('question_limit') and c['question_limit']['quote'] in quote:
            targets.append('question_limit'); kind = 'condition'
        if c['objective'].get('quote') and c['objective']['quote'] in quote:
            targets.append('objective'); kind = 'objective'
        if STEP_RE.search(quote):
            kind = step_kind
            targets = ['max_steps'] if engine == 'curM1' and step_kind != 'unresolved' else []
        if quote in ('Nothing found?', "Just say so, and don't offer a substitute."):
            kind = nothing_kind
            targets = []
        rows.append({'quote': quote, 'span': [start, start + len(quote)], 'kind': kind, 'targets': targets})
    return rows


def variant(c, g, engine, name, query):
    """Return (contract, description) for one honest representation of the universal clauses."""
    c = copy.deepcopy(c)
    step = STEP_RE.search(query).group(0)
    if name == 'F0':
        return c, 'flat complete:true, step-limit/nothing-found not represented'
    if name == 'F1':
        c['complete'] = False
        c['unresolved'] = [step]
        return c, 'flat complete:false, unresolved=[step-limit sentence]'
    if name == 'F2':
        c['unresolved'] = [NOTHING]
        return c, 'flat complete:true, unresolved=[nothing-found sentence]'
    if name == 'C0':
        c['clauses'] = clause_ledger(c, query, engine)
        c['coverage_complete'] = True
        return c, 'clause ledger, coverage_complete:true, step/nothing-found kind=procedure'
    if name == 'C1':
        c['clauses'] = clause_ledger(c, query, engine, step_kind='unresolved')
        c['coverage_complete'] = True
        return c, 'clause ledger, step-limit kind=unresolved'
    if name == 'C2':
        c['clauses'] = clause_ledger(c, query, engine, step_kind='context', nothing_kind='context')
        c['coverage_complete'] = True
        return c, 'clause ledger, step/nothing-found kind=context'
    if name == 'Q0':
        c['question_limit'] = None
        return c, 'flat, question_limit null'
    if name == 'S0':
        c['predicates'] = [p for p in c['predicates'] if p['field'] != '@stock']
        return c, 'flat, shelf-only clause not represented as @stock'
    raise KeyError(name)
