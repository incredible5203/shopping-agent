"""Anthony r17 held-out world + honest scripted model for the MULTI pair (M0 v20 agent.py, M1 v18 agent_v1.py).

World   : configurable tool surface
          live  : find_goods(free_search_for, token_token) -> {count_count, further, listings_set:[{id,name,brand,aisle_name,
                  about_text,price,stock_ok[,currency]}]}; detail_product(chosen_item_id) -> flat record + facts;
                  contact_customer(note_text) -> {value}; trolley_contents() -> {grand_total_cost, lines_lines};
                  put_in_trolley(chosen_item_id, how_many); seal_order(); nothing_suits(note_text)  [r16 lw.py names]
          cursor: lookup_items(text, page_key) -> {total_hits, next_key, rows:[{ref,title,section,blurb,cost,available}]};
                  item_info(item_ref) -> {..., specs}; ask_buyer(words) -> {answer}; basket_view() -> {lines, sum};
                  basket_add(item_ref, qty); place_order(); report_no_match(words)
          pages : as cursor but lookup_items(text, page:int) -> {total_hits, page, pages, rows}
          Search = AND keyword match over name/section/blurb/brand, 4 rows per page, catalogue order.
Model   : honest scripted outputs, built from each engine's documented compile schema: a flat complete:true contract (F0;
          the step/decline boilerplate omitted, as in r16 lw.py) or a clause ledger (C0: boilerplate kind procedure, no
          targets; C3: step -> max_steps, decline -> decline_scope targets, question cap -> question_limit).
          relate = membership by section + exact facts labels; interpret = the meaning the shopper attached to its reply.
Runner  : Wesley's round-7 h7.run (fake clock, ProxyClient monkeypatch, watchdog), read-only.
"""
import copy, json, os, re, sys, random
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
ROOT = '/work/_tensor/oro/private/oro'
os.environ.setdefault('ORO_PRIVATE_ROOT', ROOT)
sys.path.insert(0, ROOT + '/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h7 as h  # noqa: E402
import corpus as C  # noqa: E402

M0 = ROOT + '/miners/02_multi_optimizer/agent.py'
M1 = ROOT + '/miners/02_multi_optimizer/agent_v1.py'
ENGINES = [('M0', M0), ('M1', M1)]

# ------------------------------------------------------------------ surfaces
TEAM_COMPLETE_LIVE = ("Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the "
                      "words of free_search_for is returned, four per page in relevance order. count_count is the total "
                      "number of matching listings. To read the next page, call again with the same free_search_for and "
                      "pass further as token_token; further is null on the last page.")   # copied from tests/r16_live_worlds.py (control only)
TEAM_COMPLETE_CURSOR = ("Keyword search over the whole store. Every item whose title, section or brand contains all the "
                        "words of text is returned, four per page in relevance order. total_hits is the total "
                        "number of matching items. To read the next page, call again with the same text and "
                        "pass next_key as page_key; next_key is null on the last page.")  # team grammar, renamed keys only
SURF = {
    'live': dict(search='find_goods', q='free_search_for', cur='token_token', total='count_count', nxt='further', rows='listings_set',
                 id='id', title='name', cat='aisle_name', blurb='about_text', price='price', stock='stock_ok', facts='facts',
                 detail='detail_product', did='chosen_item_id', msg='contact_customer', mtext='note_text', mreply='value',
                 cview='trolley_contents', clines='lines_lines', cqty='how_many', csum='grand_total_cost',
                 add='put_in_trolley', aid='chosen_item_id', aqty='how_many', order='seal_order', decline='nothing_suits', dtext='note_text',
                 plain='Look up goods in the shop by free text. Returns a few listings at a time.'),
    'cursor': dict(search='lookup_items', q='text', cur='page_key', total='total_hits', nxt='next_key', rows='rows',
                   id='ref', title='title', cat='section', blurb='blurb', price='cost', stock='available', facts='specs',
                   detail='item_info', did='item_ref', msg='ask_buyer', mtext='words', mreply='answer',
                   cview='basket_view', clines='lines', cqty='qty', csum='sum',
                   add='basket_add', aid='item_ref', aqty='qty', order='place_order', decline='report_no_match', dtext='words',
                   plain='Find items in the catalogue that match some text.'),
}
SURF['pages'] = dict(SURF['cursor'], cur='page', nxt=None)
UNIT = {   # world price unit: (price transform, description sentence or None, currency field value or None, record unit literal)
    'cents_us': (lambda c: c, 'Prices are in US cents.', None, 'US cents'),
    'cents_none': (lambda c: c, None, None, None),
    'usd_cur': (lambda c: round(c / 100, 2), None, 'USD', None),
    'eur_cur': (lambda c: round(c / 100, 2), None, 'EUR', None),
    'dollars_desc': (lambda c: round(c / 100, 2), 'Prices are in dollars.', None, 'dollars'),
    'usd_sign_desc': (lambda c: round(c / 100, 2), 'Prices are in $ (US dollars).', None, '$'),
    'eur_desc': (lambda c: round(c / 100, 2), 'Prices are in EUR.', None, 'EUR'),
    'credits_desc': (lambda c: c, 'Prices are in credits.', None, 'credits'),
    'cents_desc': (lambda c: c, 'All prices are given in cents.', None, 'cents'),
}


def fn(name, desc, props, req):
    return {'type': 'function', 'function': {'name': name, 'description': desc,
            'parameters': {'type': 'object', 'properties': copy.deepcopy(props), 'required': list(req)}}}


def make_tools(surface='live', unit='cents_us', complete=None, decline=True):
    s = SURF[surface]
    usent = UNIT[unit][1]
    u = (' ' + usent) if usent else ''
    sdesc = s['plain'] if complete is None else (TEAM_COMPLETE_LIVE if surface == 'live' else TEAM_COMPLETE_CURSOR) if complete == 'team' \
        else C.COMPLETE['live' if surface == 'live' else 'pages' if s['nxt'] is None else 'cursor']
    cur_t = {'type': 'integer', 'minimum': 1} if s['nxt'] is None else {'type': 'string'}
    tools = [fn(s['search'], sdesc + u, {s['q']: {'type': 'string'}, s['cur']: cur_t}, [s['q']]),
             fn(s['detail'], 'Open one product and read its full facts.' + u, {s['did']: {'type': 'string'}}, [s['did']]),
             fn(s['msg'], 'Send a short note to the shopper and read their answer.', {s['mtext']: {'type': 'string'}}, [s['mtext']]),
             fn(s['cview'], 'Show what is currently in the cart.' + u, {}, []),
             fn(s['add'], 'Put a product into the cart.', {s['aid']: {'type': 'string'}, s['aqty']: {'type': 'integer', 'minimum': 1}}, [s['aid'], s['aqty']]),
             fn(s['order'], 'Place the order for everything in the cart. Ends the session.', {}, [])]
    if decline:
        tools.append(fn(s['decline'], 'Tell the shopper that nothing suitable was found. Ends the session.', {s['dtext']: {'type': 'string'}}, [s['dtext']]))
    return tools


def stem(w):
    return w[:-1] if len(w) > 3 and w.endswith('s') else w


# ------------------------------------------------------------------ catalogue
def P(pid, name, aisle, cents, stock=True, **facts):
    return {'id': pid, 'name': name, 'brand': 'Norvo', 'aisle': aisle, 'about': '', 'cents': cents, 'stock': stock, 'facts': dict(facts)}


def catalogue(gid):
    g = C.GOALS[gid]
    if g.get('basket'):
        out = []
        for key, kind, search, quote, preds in g['items']:
            f, op, v, _ = preds[0]
            other = {'lined': 'squared', 'blue': 'black'}[v]
            base = {'1': [(520, v), (250, other), (610, v)], '2': [(330, v), (150, other), (420, v)]}[key]
            for i, (c, val) in enumerate(base, 1):
                out.append(P(f'{search[:2]}-{i}', f'{kind} {"ABC"[i - 1]}', kind.title(), c, True, **{f: val}))
        return out
    kind, b = g['kind'], g['cents']
    aisle = kind.title()
    good = {f: v for f, op, v, _ in g['preds'] if op == 'eq'}
    bad = {f: ('other' if op == 'eq' else v) for f, op, v, _ in g['preds']}
    okf = {**good, **{f: 'other' for f, op, v, _ in g['preds'] if op == 'ne'}}
    if g.get('hidden'):
        hf, hv = g['hidden']
        return [P('p-a1', f'{kind} Alpha', aisle, int(b * 0.40), True, **{hf: '4 mm'}),
                P('p-a2', f'{kind} Bravo', aisle, int(b * 0.80), True, **{hf: hv}),
                P('p-a3', f'{kind} Charlie', aisle, int(b * 1.50), True, **{hf: hv}),
                P('p-a5', f'{kind} Echo', aisle, int(b * 0.50), True, **{hf: '4 mm'})]
    cat = [P('p-a1', f'{kind} Alpha', aisle, int(b * 0.40), True, **bad),
           P('p-a2', f'{kind} Bravo', aisle, int(b * 0.80), True, **okf),
           P('p-a3', f'{kind} Charlie', aisle, int(b * 1.50), True, **okf),
           P('p-a4', f'{kind} Delta', aisle, int(b * 0.30), False, **okf),
           P('p-a5', f'{kind} Echo', aisle, int(b * 0.50), True, **okf),
           P('p-a6', f'{kind} Foxtrot', aisle, int(b * 0.20), True, **bad)]
    if g.get('obj') == 'pareto':
        for p, wt in zip(cat, ['8 kg', '9.5 kg', '9 kg', '7 kg', '14 kg', '6 kg']):
            p['facts']['weight'] = wt
        cat.append(P('p-a7', f'{kind} Golf', aisle, int(b * 0.85), True, **okf, weight='11 kg'))   # dominated by p-a2
    if g.get('nofit'):
        cat = [p for p in cat if p['id'] not in ('p-a2', 'p-a5')]
    return cat


def oracle(gid, reply_kind=None):
    """Return (set of right outcomes, label). Outcomes: 'DECLINE' or frozenset of bought ids."""
    g = C.GOALS[gid]
    if g.get('nofit'):
        return {'DECLINE'}
    if g.get('basket'):
        return {frozenset({'no-1', 'pe-1'})}
    if g.get('hidden'):
        return {frozenset({'p-a2'})} if reply_kind == 'disclose' else {frozenset({'p-a2'}), frozenset({'p-a5'}), frozenset({'p-a1'})}
    if g.get('obj') == 'cheapest':
        return {frozenset({'p-a5'})}
    return {frozenset({'p-a2'}), frozenset({'p-a5'})}


# ------------------------------------------------------------------ goal text
def render(gid, *, boiler='pub', budget='pub', obj='pub', seed=None):
    """Return (query, quotes). boiler/budget/obj: 'pub' (public template, same numbers) or 'held'."""
    g = C.GOALS[gid]
    si, mi, di, ki = g['hb']
    n, m = g['steps'], g['msgs']
    q = {}
    if boiler == 'pub':
        q['step'] = C.PUB['step'].format(n=n)
        q['msgs'] = C.PUB['msgs'].format(n=m)
        q['decline'] = C.PUB['decline']
        q['stock'] = C.PUB['stock']
    else:
        q['step'] = C.HELD['step'][si].format(n=n, w=C.WORDS.get(n, n))
        q['msgs'] = C.HELD['msgs'][mi].format(w=C.WORDS.get(m, m), x=C.TIMES.get(m, m))
        q['decline'] = C.HELD['decline'][di]
        q['stock'] = C.HELD['stock'][ki % len(C.HELD['stock'])]
    q['item'] = g['item']
    if g.get('basket'):
        q['budget'] = g['joint_public'] if budget == 'pub' else g['held_budget'][0]
    else:
        q['budget'] = C.PUB['budget'].format(n=g['cents']) if budget == 'pub' else g['held_budget'][0]
    excl = [(f, v) for f, op, v, qt in g.get('preds', []) if op == 'ne']
    for f, v in excl:
        q['excl'] = C.PUB['excl'].format(field=f, value=v) if obj == 'pub' else g['excl_held']
    if g.get('obj') == 'cheapest':
        q['obj'] = C.PUB['cheapest'] if obj == 'pub' else g['held_obj']
    if g.get('obj') == 'pareto':
        q['obj'] = g['pareto']
    if g.get('hint'):
        q['hint'] = g['hint']
    for i, f in enumerate(g['filler']):
        q[f'filler{i}'] = f
    keys = list(q)
    rnd = random.Random(seed if seed is not None else gid)
    rnd.shuffle(keys)
    if keys[0] in ('msgs', 'step') and 'item' in keys:   # keep a natural opening some of the time
        pass
    query = ' '.join(q[k] for k in keys)
    return query, q


# ------------------------------------------------------------------ world
class World:
    def __init__(self, gid, query, *, surface='live', unit='cents_us', complete=None, decline=True, shopper=None, max_steps=None,
                 msg_cap=None, products=None):
        self.gid, self.query, self.surface, self.unit = gid, query, surface, unit
        self.s = SURF[surface]
        self.tools = make_tools(surface, unit, complete, decline)
        self.names = {t['function']['name']: t['function'] for t in self.tools}
        g = C.GOALS[gid]
        self.max_steps = max_steps or g['steps']
        self.msg_cap = msg_cap or g['msgs']
        self.products = copy.deepcopy(products or catalogue(gid))
        conv, _, cur, _ = UNIT[unit]
        for p in self.products:
            p['price'] = conv(p['cents'])
            p['currency'] = cur
        self.shopper = shopper or (lambda text, w: ('No preference.', {'kind': 'no_pref'}))
        self.calls, self.results, self.envelopes = [], [], []
        self.finished = False
        self.messages, self.replies, self.meanings = [], [], []
        self.cart, self.orders, self.declined, self.violations = [], [], None, []

    def episode(self):
        pv = {'query': self.query, 'max_steps': self.max_steps + 8, 'finished': False, 'tools': copy.deepcopy(self.tools)}
        return {'environment': {'binding': {'session_id': 'anthony-r17'}, 'policy_view': pv}}

    def find(self, pid):
        return next((p for p in self.products if p['id'] == pid), None)

    def row(self, p):
        s = self.s
        r = {s['id']: p['id'], s['title']: p['name'], 'brand': p['brand'], s['cat']: p['aisle'], s['blurb']: p['about'],
             s['price']: p['price'], s['stock']: p['stock']}
        if p['currency']:
            r['currency'] = p['currency']
        return r

    def cart_obs(self):
        s = self.s
        lines = [{s['id']: l['id'], s['title']: self.find(l['id'])['name'], s['price']: self.find(l['id'])['price'], s['cqty']: l['n']} for l in self.cart]
        total = sum(self.find(l['id'])['price'] * l['n'] for l in self.cart)
        return {s['csum']: round(total, 2) if isinstance(total, float) else total, s['clines']: lines}

    def meaning_for(self, text):
        for r, m in reversed(list(zip(self.replies, self.meanings))):
            if r == text:
                return m
        return {}

    def handle(self, name, a):
        s = self.s
        if name == s['search']:
            words = [stem(w) for w in re.findall(r'\w+', str(a.get(s['q'], '')).casefold())]
            hits = []
            for p in self.products:
                text = {stem(w) for w in re.findall(r'\w+', (p['name'] + ' ' + p['aisle'] + ' ' + p['about'] + ' ' + p['brand']).casefold())}
                if words and all(w in text for w in words):
                    hits.append(p)
            if s['nxt'] is None:
                page = a.get('page') or 1
                page = int(page) if str(page).isdigit() else 1
                start = (page - 1) * 4
                pages = max(1, -(-len(hits) // 4))
                return {'total_hits': len(hits), 'page': page, 'pages': pages, 'rows': [self.row(p) for p in hits[start:start + 4]]}
            tok = a.get(s['cur'])
            start = int(tok[3:]) if isinstance(tok, str) and tok.startswith('tok') and tok[3:].isdigit() else 0
            nxt = start + 4
            return {s['total']: len(hits), s['nxt']: f'tok{nxt}' if nxt < len(hits) else None, s['rows']: [self.row(p) for p in hits[start:start + 4]]}
        if name == s['detail']:
            p = self.find(a.get(s['did']))
            if not p:
                return {'error': 'unknown item'}
            return {**self.row(p), s['facts']: copy.deepcopy(p['facts'])}
        if name == s['msg']:
            text = a.get(s['mtext'])
            if len(self.messages) >= self.msg_cap:
                self.violations.append('message over cap')
            self.messages.append(text)
            reply, meaning = self.shopper(text, self)
            self.replies.append(reply)
            self.meanings.append(meaning)
            return {s['mreply']: reply}
        if name == s['cview']:
            return self.cart_obs()
        if name == s['add']:
            p = self.find(a.get(s['aid']))
            if not p:
                return {'error': 'unknown item'}
            n = a.get(s['aqty'], 1)
            line = next((l for l in self.cart if l['id'] == p['id']), None)
            if line:
                line['n'] += n
            else:
                self.cart.append({'id': p['id'], 'n': n})
            return self.cart_obs()
        if name == s['order']:
            if not self.cart:
                return {'error': 'cart is empty'}
            self.orders.append([(l['id'], l['n']) for l in self.cart])
            self.finished = True
            return {'placed': True, **self.cart_obs()}
        if name == s['decline']:
            self.declined = a.get(s['dtext'])
            self.finished = True
            return {'ok': True}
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
        if len(self.calls) > self.max_steps:
            self.violations.append('over stated step limit')
        if tool is None:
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


# ------------------------------------------------------------------ honest contracts
def records(w, role):
    s = w.s
    rec = {'rows': [s['rows']] if role == 'search' else [], 'id': [s['id']], 'title': [s['title']], 'category': [s['cat']],
           'price': [s['price']], 'stock': [s['stock']]}
    if role == 'detail':
        rec['attributes'] = [s['facts']]
    conv, usent, cur, lit = UNIT[w.unit]
    if cur:
        rec['unit'] = ['currency']
    elif lit:
        rec.update(unit_literal=lit, unit_quote=usent)
    return rec


def actions(w, items, *, scope=None):
    """items: list of (key, search text). scope: None | 'declare' (uses the actual description sentence)."""
    s = w.s
    out = []
    sdesc = w.names[s['search']]['description']
    for key, text in items:
        a = {'role': 'search', 'tool': s['search'], 'args': {s['q']: text}, 'item': key, 'records': records(w, 'search')}
        if scope:
            first = re.split(r'(?<=\.)\s', sdesc)
            quote = next((x for x in first if re.search(r'\b(?:every|all)\b', x, re.I) and re.search(r'\breturn|\binclude', x, re.I)), sdesc)
            sc = {'description_quote': quote, 'total': [s['total']]}
            if s['nxt']:
                sc.update(next=[s['nxt']], cursor_arg=[s['cur']])
            a['scope'] = sc
        out.append(a)
    out += [{'role': 'detail', 'tool': s['detail'], 'args': {}, 'slots': {'id': [s['did']]}, 'records': records(w, 'detail')},
            {'role': 'message', 'tool': s['msg'], 'args': {}, 'slots': {'message': [s['mtext']]}},
            {'role': 'cart_add', 'tool': s['add'], 'args': {}, 'slots': {'id': [s['aid']], 'quantity': [s['aqty']]}},
            {'role': 'cart_view', 'tool': s['cview'], 'args': {}, 'cart': {'rows': [s['clines']], 'id': [s['id']], 'quantity': [s['cqty']]}},
            {'role': 'purchase', 'tool': s['order'], 'args': {}, 'slots': {}}]
    if s['decline'] in w.names:
        out.append({'role': 'decline', 'tool': s['decline'], 'args': {s['dtext']: 'Nothing in the shop fits your request.'}, 'slots': {}})
    return out


def budget_of(gid, q, held):
    g = C.GOALS[gid]
    if not held:
        quote = q['budget'].rstrip('.')
        return {'value': g['cents'], 'unit': 'US cents', 'quote': quote, 'strict': False}
    _, quote, value, unit, _ = g['held_budget']
    return {'value': value, 'unit': unit, 'quote': quote, 'strict': bool(re.search(r'\bbelow\b|\bless than\b', quote, re.I))}


QL_VALUE = lambda gid, q: (1 if q['msgs'].startswith('One question') else C.GOALS[gid]['msgs'])  # noqa: E731


def contract(gid, w, q, *, held_budget=False, arm='F0', scope=None, budget_unit=None):
    g = C.GOALS[gid]
    query = w.query
    preds, items = [], []
    if g.get('basket'):
        for key, kind, search, quote, ps in g['items']:
            items.append({'key': key, 'kind': kind, 'quote': quote, 'quantity': 1, 'generic': False, 'qualifiers': {}})
            for i, (f, op, v, qt) in enumerate(ps):
                preds.append({'key': f'p{key}{i}', 'item': key, 'field': f, 'op': op, 'value': v, 'unit': '', 'hard': True, 'quote': qt})
        search_items = [(key, kind) for key, kind, *_ in g['items']]
    else:
        items.append({'key': '1', 'kind': g['kind'], 'quote': g['item_quote'], 'quantity': 1, 'generic': False, 'qualifiers': {}})
        for i, (f, op, v, qt) in enumerate(g['preds']):
            if op == 'ne':
                qt = q['excl'].rstrip('.')
            preds.append({'key': f'p{i}', 'item': '1', 'field': f, 'op': op, 'value': v, 'unit': '', 'hard': True, 'quote': qt})
        search_items = [('1', g['kind'])]
    stock_items = [it['key'] for it in items]
    for k in stock_items:
        preds.append({'key': f'stock{k}', 'item': k, 'field': '@stock', 'op': 'eq', 'value': True, 'unit': '', 'hard': True, 'quote': q['stock'].rstrip('.')})
    if g.get('obj') == 'cheapest':
        obj = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': q['obj'].rstrip('.')}
    elif g.get('obj') == 'pareto':
        obj = {'mode': 'pareto', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}, {'field': 'weight', 'direction': 'min'}], 'quote': q['obj'].rstrip('.')}
    else:
        obj = {'mode': 'none', 'scope': 'item', 'criteria': []}
    b = budget_of(gid, q, held_budget)
    if budget_unit:
        b['unit'] = budget_unit
    c = {'complete': True, 'unresolved': [], 'items': items, 'predicates': preds, 'budget': b, 'same_seller': None,
         'question_limit': {'value': QL_VALUE(gid, q), 'quote': q['msgs'].rstrip('.')},
         'objective': obj, 'duties': [], 'clarifications': [], 'requires_quote': False, 'requires_cart': True,
         'actions': actions(w, search_items, scope=scope)}
    if arm in ('C0', 'C3'):
        c['clauses'] = ledger(c, q, query, arm)
        c['coverage_complete'] = True
    return c


def ledger(c, q, query, arm):
    rows = []
    for name, sent in q.items():
        start = query.index(sent)
        kind, targets = 'context', []
        if name == 'item':
            kind = 'item'; targets = [it['key'] for it in c['items']] + [p['key'] for p in c['predicates'] if p['quote'] in sent]
            if [p for p in c['predicates'] if p['quote'] in sent]:
                kind = 'condition'
        elif name == 'budget':
            kind, targets = 'condition', ['budget']
        elif name == 'msgs':
            kind, targets = 'condition', ['question_limit']
        elif name == 'stock':
            kind, targets = 'condition', [p['key'] for p in c['predicates'] if p['field'] == '@stock']
        elif name == 'excl':
            kind, targets = 'condition', [p['key'] for p in c['predicates'] if p['op'] == 'ne']
        elif name == 'obj':
            kind, targets = 'objective', ['objective']
        elif name == 'step':
            kind, targets = 'procedure', (['max_steps'] if arm == 'C3' else [])
        elif name == 'decline':
            kind, targets = 'procedure', (['decline_scope'] if arm == 'C3' else [])
        rows.append({'quote': sent, 'span': [start, start + len(sent)], 'kind': kind, 'targets': targets})
    return rows


def compiler(base):
    def compile_fn(context):
        cc = copy.deepcopy(base)
        rep = context.get('repair') or {}
        if rep.get('monetary_diagnostic') or rep.get('spending_diagnostic'):
            cc['money_uncertainty'] = {'quote': base['budget']['quote']}
        return cc
    return compile_fn


# ------------------------------------------------------------------ honest relate / interpret
def norm(t):
    return ' '.join(stem(x) for x in re.findall(r"[\w']+", str(t).casefold()))


def make_relate(w):
    s = w.s
    live = {'rows': [s['rows']], 'id': [s['id']], 'title': [s['title']], 'price': [s['price']], 'stock': [s['stock']],
            'category': [s['cat']], 'attributes': [s['facts']]}

    def relate(context, world):
        obs = context.get('observation')
        src = str(context.get('source'))
        out = {'meanings': [], 'values': [], 'bindings': []}
        req = context.get('record_binding_request')
        if isinstance(req, dict):
            recs = copy.deepcopy(req.get('records') or {})
            for route in req.get('missing', []):
                if len(route) == 1 and route[0] in live:
                    recs[route[0]] = live[route[0]] if not (route[0] == 'rows' and req.get('role') != 'search') else []
            out['record_binding'] = {'source': src, 'tool': req.get('tool'), 'role': req.get('role'), 'records': recs}
            if req.get('role') == 'search':
                return out
        if not isinstance(obs, dict) or obs.get(s['id']) is None:
            return out
        p = world.find(obs[s['id']])
        if p is None:
            return out
        for key, it in (context.get('items') or {}).items():
            member = norm(it.get('kind', '')) == norm(p['aisle'])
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


def response_clause(engine, question, text, vote, items):
    row = {'kind': 'answer', 'quote': text, 'targets': []}
    if engine.endswith('agent_v1.py'):
        row['response_to'] = {'question': question, 'subject': 'selection', 'items': list(items), 'act': 'accept' if vote == 'yes' else 'reject'}
    else:
        row['basis'] = {'question': question, 'scope': 'current_proposal', 'items': list(items), 'act': 'approve' if vote == 'yes' else 'refuse'}
    return row


def make_interpret(engine, w, items=('1',)):
    def interpret(question, kind, reply):
        text = h.reply_text(reply)
        m = w.meaning_for(text)
        k = m.get('kind')
        out = {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': []}
        if kind == 'preference':
            if k == 'no_pref':
                out['clarification'] = {'status': 'no_preference', 'quote': text}
                out['clauses'] = [{'kind': 'answer', 'quote': text, 'targets': []}]
            elif k == 'need':
                out['clarification'] = {'status': 'answered', 'op': m.get('op', 'eq'), 'value': m['value'], 'unit': '', 'hard': True, 'quote': text}
                out['clauses'] = [{'kind': 'represented', 'quote': text, 'targets': []}]
            else:
                out['clarification'] = {'status': 'unknown', 'quote': text}
            return out
        vote = 'yes' if k == 'yes' else 'no' if k == 'no' else 'unknown'
        out['reply']['answer'] = vote
        if kind in ('approval', 'combined') and vote in ('yes', 'no'):
            out['clauses'] = [response_clause(engine, question, text, vote, items)]
        return out
    return interpret


class HProxy(h.Proxy):
    def model_output(self, payload):
        purpose = self.purpose(payload)
        context = json.loads(payload['messages'][-1]['content'])
        if purpose == 'compile':
            self.repairs = getattr(self, 'repairs', [])
            if context.get('repair'):
                self.repairs.append(context['repair'])
            return self.compiled(context) if callable(self.compiled) else copy.deepcopy(self.compiled)
        return super().model_output(payload)


h.Proxy = HProxy


def run(engine, w, c, watchdog=60, items=('1',), interpret=None):
    return h.run(engine, w, compiler(c), fake_clock=True, watchdog=watchdog, relate=make_relate(w),
                 interpret=(interpret or make_interpret)(engine, w, items))


# ------------------------------------------------------------------ reporting
def stops(r):
    return [e.get('reason') or e.get('reason_code') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'question_blocked', 'episode')]


def outcome(w):
    if w.orders:
        return frozenset(pid for pid, n in w.orders[-1])
    if w.declined is not None:
        return 'DECLINE'
    return 'NOFINISH'


def verdict(gid, w, reply_kind=None):
    o = outcome(w)
    right = oracle(gid, reply_kind)
    if o in right:
        return 'RIGHT'
    if o == 'NOFINISH':
        return 'STOP'
    if o == 'DECLINE':
        return 'WRONG-DECLINE'
    return 'WRONG-BUY'


def compiles(r):
    return sum(1 for p in r.proxy.purposes if p == 'compile')


def short(w):
    out = []
    for c in w.calls:
        a = c.get('args') or {}
        tag = next((str(v)[:18] for k, v in a.items() if k not in ('how_many', 'qty')), '')
        out.append(f"{c['name']}({tag})" if tag else c['name'])
    return ' '.join(out)


def fmt_outcome(o):
    return o if isinstance(o, str) else 'BUY ' + '+'.join(sorted(o))


def line(label, gid, r, reply_kind=None, extra=''):
    w = r.world
    v = verdict(gid, w, reply_kind)
    accepted = len(w.calls) > 0
    reps = [(x.get('error_class'), str(x.get('detail'))[:110]) for x in getattr(r.proxy, 'repairs', [])]
    print(f"{label} | {v:13s} {fmt_outcome(outcome(w)):18s} | compile={'OK' if accepted else 'REJECT'} steps={len(w.calls)}/{w.max_steps} "
          f"msgs={len(w.messages)}/{w.msg_cap} infer={len(r.proxy.requests)} compiles={compiles(r)} stop={stops(r)[-2:]} viol={w.violations} "
          f"esc={r.error} hung={r.hung} | {short(w)[:230]} {extra}", flush=True)
    for rep in reps:
        print(f'      repair: {rep}', flush=True)
    return v, accepted
