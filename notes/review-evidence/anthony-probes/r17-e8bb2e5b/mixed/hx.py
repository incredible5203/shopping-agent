"""Anthony r17 held-out harness: generic world + honest scripted models for X0 (planner/actor) and X1 (interpreter).

Built on Anthony's r16 livefx.py (same proxy stubs, same honest-model conventions), generalised to:
- any corpus goal, public-wording or held-out wording (corpus.build_goal; per-sentence honest role annotations);
- any tool surface (live names, or re-randomised names/keys/page numbers from corpus.TOOL_SURFACES);
- any money form (unit literal, decimal prices, currency field, unit statement);
- control or fresh shopper replies.
The scripted models see only the goal annotation (what an ideal model would understand), the tools and the observations.
"""
import copy, json, re, sys, os
from types import SimpleNamespace
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
import corpus as C

# Team-invented "complete" description (tests/r16_live_worlds.py SEARCH_DESCRIPTIONS['complete'], copied verbatim);
# used ONLY as the matched control for completeness wording.
TEAM_COMPLETE = ("Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the "
                 "words of free_search_for is returned, four per page in relevance order. count_count is the total "
                 "number of matching listings. To read the next page, call again with the same free_search_for and "
                 "pass further as token_token; further is null on the last page.")
LIVE_PLAIN = ('Search the shop listings by free text. Returns up to four listings per page in listings_set, the number of matches in '
              'count_count, and a further token for the next page (null when there are no more).')
# The team grammar transplanted onto the re-randomised T1 names (isolates names/keys from description wording).
T1_TEAMGRAMMAR = ("Keyword search over the whole store. Every item whose title, section or brand contains all the words of text "
                  "is returned, four per page in relevance order. total_hits is the total number of matching items. To read the "
                  "next page, call again with the same text and pass next_key as page_key; next_key is null on the last page.")


CART_DESC = dict(add='Add a quantity of a listing to the cart.', order='Place the order for everything in the cart. Ends the session.',
                 decline='Decline the request when nothing suitable is found. Ends the session.')
# Post-freeze additions (targeted overlap grep in overlap_final.txt): natural identity confirmations.
CONFIRM_SET = [C.CONFIRM_FRESH, "Yes, that's exactly the sort of thing I meant.", "That's right, that's the kind I'm after.",
               "Correct, that one counts.", "Sure is, go on."]
# Money answers in the goal's own literal unit (r16 wording "Yes, that is my limit: no more than N <unit>.").
MONEY_ANSWER = {None: 'Yes, that is my limit: no more than {b} US cents.', 'U1_dollars_sign': 'Yes, that is my limit: no more than ${b}.',
                'U2_plain_cents': 'Yes, that is my limit: no more than {b} cents.', 'U3_dollars_words': 'Yes, that is my limit: no more than {b} dollars.',
                'U4_euro': 'Yes, that is my limit: no more than EUR {b}.', 'U5_credits_strict': 'Yes, it has to be below {b} credits.'}


def surface(name):
    """Normalised surface spec. A '+cartdesc' suffix swaps in the r16 cart-wording add/order/decline descriptions."""
    if name.endswith('+cartdesc'):
        s = surface(name[:-len('+cartdesc')])
        for k, v in CART_DESC.items():
            s[k]['desc'] = v
        return s
    if name.startswith('live'):
        s = dict(
            search=dict(name='find_goods', desc=TEAM_COMPLETE if name == 'live_complete' else LIVE_PLAIN, q='free_search_for', cur='token_token',
                        rows='listings_set', total='count_count', next='further', mode='cursor', pages=None),
            detail=dict(name='detail_product', desc='Open one listing by its id and return its full current record: facts, price and whether it is on the shelf (stock_ok).', id='chosen_item_id'),
            message=dict(name='contact_customer', desc='Send one message to the customer and receive their reply as value. Each message counts against the message limit stated in the request.', arg='note_text', reply='value'),
            cart=dict(name='trolley_contents', desc='Show the current trolley lines and grand_total_cost.', lines='lines_lines', sum='grand_total_cost', qty='how_many'),
            add=dict(name='add_to_trolley', desc='Add a quantity of a listing to the cart.', id='chosen_item_id', qty='how_many'),
            order=dict(name='place_trolley_order', desc='Place the order for everything in the cart. Ends the session.'),
            decline=dict(name='decline_request', desc='Decline the request when nothing suitable is found. Ends the session.', arg='why_text'),
            rec=dict(id='id', name='name', price='price', stock='stock_ok', facts='facts', category='aisle_name'))
        return s
    base = 'T1_key_nocomplete' if name == 'T1_teamgrammar' else name
    t = C.TOOL_SURFACES[base]
    inv = lambda d: {v: k for k, v in d.items()}
    sname, sdesc, sargs, souts = t['search']
    a = inv(sargs)
    s = dict(
        search=dict(name=sname, desc=T1_TEAMGRAMMAR if name == 'T1_teamgrammar' else sdesc, q=a['q'], cur=a.get('cursor', a.get('page')),
                    rows=souts['rows'], total=souts['total'], next=souts.get('next'), mode='page' if 'page' in a else 'cursor', pages=souts.get('pages')),
        detail=dict(name=t['detail'][0], desc=t['detail'][1], id=inv(t['detail'][2])['id']),
        message=dict(name=t['message'][0], desc=t['message'][1], arg=inv(t['message'][2])['text'], reply='answer'),
        cart=dict(name=t['cart'][0], desc=t['cart'][1], lines=t['cart'][2]['lines'], sum=t['cart'][2]['sum'], qty='quantity'),
        add=dict(name=t['add'][0], desc=t['add'][1], id=inv(t['add'][2])['id'], qty=inv(t['add'][2]).get('qty')),
        order=dict(name=t['order'][0], desc=t['order'][1]),
        decline=dict(name=t['decline'][0], desc=t['decline'][1], arg=inv(t['decline'][2])['text']),
        rec=dict(t['rec']))
    return s


def fn(name, desc, props, req):
    return {'type': 'function', 'function': {'name': name, 'description': desc,
            'parameters': {'type': 'object', 'properties': props, 'required': req, 'additionalProperties': False}}}


class HWorld:
    def __init__(self, g, *, wording='pub', surf='live_complete', money=None, reply='control', nofit=False, variant=0, page=4,
                 boundary=False, unit_choice=None, money_reply=None):
        self.g, self.wording, self.surf_name, self.money_name, self.reply_mode = g, wording, surf, money, reply
        self.goal, self.sents, self.limits, self.budget = C.build_goal(g, wording, money=money, variant=variant)
        self.max_steps, self.qlimit = self.limits['steps'], self.limits['questions']
        self.S = surface(surf)
        self.page = page
        self.unit_choice = unit_choice
        self.money_reply = money_reply
        scale = self.budget['scale']
        conv = (lambda c: round(c * scale, 2)) if scale != 1 else (lambda c: c)
        prods = [dict(id=pid, name=nm, price=conv(pc), facts=dict(f), stock=st, aisle=g['aisle']) for pid, nm, pc, f, st in g['products']]
        if boundary:   # an otherwise-eligible listing priced exactly at the budget (strictness witness)
            f = {}
            for fld, op, v in g['reqs']:
                f[fld] = v if op == 'eq' else 'other'
            prods.append(dict(id=g['gid'].lower() + '-edge', name='Boundary ' + g['kind'], price=self.budget['value'], facts=f, stock=True, aisle=g['aisle']))
        if nofit:
            prods = [p for p in prods if not self.eligible(p)]
        self.products = prods
        self.calls, self.obs, self.cart, self.messages, self.replies = [], [], [], [], []
        self.reply_kind = {}
        self.orders, self.declined, self.finished, self.limit_hit = [], None, False, False
        self.ii = 0
        self.tools = self._tools()

    # ---- truth
    def eligible(self, p):
        b = self.budget
        if not p['stock'] or (p['price'] >= b['value'] if b['strict'] else p['price'] > b['value']):
            return False
        for f, op, v in self.g['reqs']:
            have = str(p['facts'].get(f, '')).casefold()
            if (op == 'eq' and have != v.casefold()) or (op == 'ne' and have == v.casefold()):
                return False
        return True

    def correct_ids(self):
        ok = [p for p in self.products if self.eligible(p)]
        if self.g['cheapest'] and ok:
            m = min(p['price'] for p in ok)
            ok = [p for p in ok if p['price'] == m]
        return {p['id'] for p in ok}

    def verdict(self):
        if self.orders:
            ids = {l['id'] for l in self.orders[-1]}
            return ('CORRECT-BUY ' if ids <= self.correct_ids() and len(ids) == 1 else 'WRONG-BUY ') + ','.join(sorted(ids))
        if self.declined:
            return 'DECLINE ' + ('(correct)' if not self.correct_ids() else '(WRONG)')
        return 'UNFINISHED'

    def cls(self):
        v = self.verdict()
        if v.startswith('CORRECT') or v == 'DECLINE (correct)':
            return 'pass'
        if v.startswith('WRONG') or v == 'DECLINE (WRONG)':
            return 'WRONG'
        return 'stop'

    # ---- tools
    def unit_text(self):
        u = self.budget.get('unit_desc')
        return (' ' + u) if u else ''

    def _tools(self):
        S, u = self.S, self.unit_text()
        sp = {S['search']['q']: {'type': 'string'}, S['search']['cur']: {'type': 'integer' if S['search']['mode'] == 'page' else 'string'}}
        out = [fn(S['search']['name'], S['search']['desc'] + u, sp, [S['search']['q']]),
               fn(S['detail']['name'], S['detail']['desc'] + u, {S['detail']['id']: {'type': 'string'}}, [S['detail']['id']]),
               fn(S['message']['name'], S['message']['desc'], {S['message']['arg']: {'type': 'string'}}, [S['message']['arg']]),
               fn(S['cart']['name'], S['cart']['desc'] + u, {}, [])]
        ap = {S['add']['id']: {'type': 'string'}}
        if S['add']['qty']:
            ap[S['add']['qty']] = {'type': 'integer', 'minimum': 1}
        out += [fn(S['add']['name'], S['add']['desc'], ap, list(ap)),
                fn(S['order']['name'], S['order']['desc'], {}, []),
                fn(S['decline']['name'], S['decline']['desc'], {S['decline']['arg']: {'type': 'string'}}, [S['decline']['arg']])]
        return out

    def episode(self):
        pv = {'query': self.goal, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False, 'opening': None}
        return {'environment': {'binding': {'session_id': 'anthony-r17-heldout'}, 'policy_view': pv}}

    def record(self, p, full):
        R = self.S['rec']
        r = {R['id']: p['id'], R['name']: p['name'], R['price']: p['price'], R['stock']: p['stock'], R['category']: p['aisle'], 'brand': 'Orvane'}
        if self.budget.get('currency'):
            r['currency'] = self.budget['currency']
        if full:
            r[R['facts']] = copy.deepcopy(p['facts'])
        return r

    def prod(self, pid):
        return next((p for p in self.products if p['id'] == pid), None)

    def cart_obs(self):
        S, R = self.S, self.S['rec']
        lines = [{R['id']: l['id'], R['name']: self.prod(l['id'])['name'], R['price']: self.prod(l['id'])['price'], S['cart']['qty']: l['qty']} for l in self.cart]
        tot = sum(self.prod(l['id'])['price'] * l['qty'] for l in self.cart)
        return {S['cart']['sum']: round(tot, 2) if isinstance(tot, float) else tot, S['cart']['lines']: lines}

    def search_rows(self, text):
        words = [w for w in re.findall(r'[a-z0-9.]+', str(text).casefold()) if len(w) > 1]
        out = []
        for p in self.products:
            hay = (p['name'] + ' ' + p['aisle'] + ' ' + ' '.join(map(str, p['facts'].values()))).casefold()
            if words and all(w in hay or w.rstrip('s') in hay for w in words):
                out.append(p)
        return sorted(out, key=lambda p: p['id'])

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

    def handle(self, name, args):
        S = self.S
        if name == S['search']['name']:
            sd = S['search']
            rows = self.search_rows(args.get(sd['q'], ''))
            if sd['mode'] == 'page':
                pg = int(args.get(sd['cur']) or 1)
                npages = max(1, -(-len(rows) // self.page))
                chunk = rows[(pg - 1) * self.page: pg * self.page]
                return {sd['rows']: [self.record(p, False) for p in chunk], sd['total']: len(rows), 'page': pg, sd['pages']: npages}
            cur = str(args.get(sd['cur']) or '')
            start = int(cur[1:]) if re.fullmatch(r'k\d+', cur) else 0
            chunk = rows[start:start + self.page]
            nxt = 'k%d' % (start + self.page) if start + self.page < len(rows) else None
            return {sd['total']: len(rows), sd['next']: nxt, sd['rows']: [self.record(p, False) for p in chunk]}
        if name == S['detail']['name']:
            p = self.prod(args.get(S['detail']['id']))
            return self.record(p, True) if p else {'error': 'unknown item'}
        if name == S['message']['name']:
            text = str(args.get(S['message']['arg'], ''))
            self.messages.append(text)
            if len(self.messages) > self.qlimit:
                self.limit_hit = True
                return {S['message']['reply']: None, 'error': 'message allowance used up'}
            r = self.shopper(text)
            self.replies.append((text, r))
            return {S['message']['reply']: r}
        if name == S['cart']['name']:
            return self.cart_obs()
        if name == S['add']['name']:
            p = self.prod(args.get(S['add']['id']))
            if not p:
                return {'error': 'unknown item'}
            q = args.get(S['add']['qty'], 1) if S['add']['qty'] else 1
            line = next((l for l in self.cart if l['id'] == p['id']), None)
            if line:
                line['qty'] += q
            else:
                self.cart.append({'id': p['id'], 'qty': q})
            return self.cart_obs()
        if name == S['order']['name']:
            if not self.cart:
                return {'error': 'basket is empty'}
            self.orders.append([dict(l) for l in self.cart])
            self.finished = True
            return dict(self.cart_obs(), order_ref='o-1')
        if name == S['decline']['name']:
            self.declined = dict(args)
            self.finished = True
            return {'status': 'closed without an order'}
        return {'error': 'unknown tool'}

    # ---- shopper
    def req_sentence(self, rid):
        return next(t for t, r in self.sents if 'req:' + rid in r)

    def shopper(self, text):
        t = text.casefold()
        fresh = self.reply_mode == 'fresh'
        fresh_indiff = fresh or self.reply_mode == 'fresh-indiff'
        fresh_confirm = fresh or self.reply_mode.startswith('fresh-confirm')
        confirm = C.CONFIRM_FRESH if fresh else CONFIRM_SET[int(self.reply_mode[-1])] if self.reply_mode.startswith('fresh-confirm') else 'Yes.'
        def say(r, kind):
            self.reply_kind[r] = kind
            return r
        if 'withdraw' in t:
            return say('Yes.', 'yes')
        if re.search(r'^did ".*" mean', t):
            return say('Yes.', 'meaning-yes')
        if re.search(r'your requested', t) and 'requirement for' not in t:
            pid = next((p['id'] for p in self.products if p['id'].casefold() in t), None)
            ok = pid is not None
            return say(confirm if ok else 'No.', 'member-yes' if ok else 'member-no')
        m = re.search(r'requirement for (.+?)\?|preferred (.+?) for|preference for (.+?)\?|what do you require for (.+?)\?', t)
        if m:
            asked = next(x for x in m.groups() if x).strip()
            for i, (f, op, v) in enumerate(self.g['reqs']):
                if f.replace('_', ' ') in asked:
                    if not fresh_indiff:
                        return say('As I said: %s' % self.req_sentence('r%d' % i), 'need')
                    tpl = C.NEED_FRESH[self.ii % len(C.NEED_FRESH)] if op == 'eq' else C.NEED_FRESH_NE[self.ii % len(C.NEED_FRESH_NE)]
                    self.ii += 1
                    r = tpl.format(value=v)
                    return say(r[0].upper() + r[1:], 'need')
            mk = re.fullmatch(r'(fresh|live)-indiff(\d)', self.reply_mode)
            if mk:
                import livefx
                return say((C.INDIFF_FRESH if mk.group(1) == 'fresh' else livefx.LIVE_INDIFFERENT)[int(mk.group(2))], 'indiff')
            if not fresh_indiff:
                return say('No preference.', 'indiff')
            r = C.INDIFF_FRESH[self.ii % len(C.INDIFF_FRESH)]
            self.ii += 1
            return say(r, 'indiff')
        if re.search(r'us cents|cents|dollar|euro|eur\b|credits|\$|spend|budget|price limit', t):
            b = self.budget['value']
            b = ('%.2f' % b) if isinstance(b, float) else b
            if self.money_reply:
                return say(self.money_reply.format(b=b), 'money')
            if fresh and not self.money_name:
                return say(C.MONEY_FRESH.format(b=b), 'money')
            return say(MONEY_ANSWER[self.money_name].format(b=b), 'money')
        if re.search(r'\b(may i|shall i|can i|ok to|okay to|go ahead|should i)\b.*\b(order|buy|purchase|place|checkout)\b', t):
            return say('Yes, go ahead.', 'approve')
        return say(C.UNCLEAR_REPLY, 'unclear')

    def short(self):
        out = []
        for c in self.calls:
            a = c['args']
            if c['name'] == self.S['message']['name']:
                out.append('MSG(%s)' % str(a.get(self.S['message']['arg'], ''))[:70])
            else:
                out.append('%s(%s)' % (c['name'], ','.join(str(v)[:24] for v in a.values())))
        return out


# ------------------------------------------------------------------ honest model knowledge shared by both engines
class Knowledge:
    def __init__(self, w):
        self.w = w
        S = w.S
        self.kind_quote = re.search(re.escape(w.g['kind']), w.goal, re.I).group(0)

    def sentence(self, role):
        return next((t for t, r in self.w.sents if role in r), None)

    def obs(self):
        w, S = self.w, self.w.S
        listed, details, searches = [], {}, []
        for i, (c, o) in enumerate(zip(w.calls, w.obs), 1):
            if c['name'] == S['search']['name']:
                searches.append((i, c['args'], o))
                for r in o.get(S['search']['rows'], []) or []:
                    rid = r[S['rec']['id']]
                    if rid not in listed:
                        listed.append(rid)
            elif c['name'] == S['detail']['name'] and S['rec']['facts'] in o:
                details[o[S['rec']['id']]] = (i, o)
        return listed, details, searches

    def ok_record(self, o):
        w, R = self.w, self.w.S['rec']
        b = w.budget
        if o.get(R['stock']) is not True:
            return False
        price = o.get(R['price'])
        if not isinstance(price, (int, float)) or (price >= b['value'] if b['strict'] else price > b['value']):
            return False
        for f, op, v in w.g['reqs']:
            have = str(o[R['facts']].get(f, '')).casefold()
            if (op == 'eq' and have != v.casefold()) or (op == 'ne' and have == v.casefold()):
                return False
        return True

    def target(self):
        _, details, _ = self.obs()
        ok = [o for _, o in details.values() if self.ok_record(o)]
        R = self.w.S['rec']
        return min(ok, key=lambda o: (o[R['price']], o[R['id']]))[R['id']] if ok else None

    def chain(self):
        """(complete?, last search step, args) for the exact-kind query chain."""
        w, sd = self.w, self.w.S['search']
        _, _, searches = self.obs()
        own = [(i, a, o) for i, a, o in searches if a.get(sd['q']) == self.kind_quote.casefold()]
        if not own:
            return False, None, None
        i, a, o = own[-1]
        if sd['mode'] == 'page':
            done = o.get('page') == o.get(sd['pages'])
        else:
            done = o.get(sd['next']) is None
        return done, i, o

    def next_search(self):
        w, sd = self.w, self.w.S['search']
        _, _, searches = self.obs()
        q = self.kind_quote.casefold()
        own = [(i, a, o) for i, a, o in searches if a.get(sd['q']) == q]
        if not own:
            return {sd['q']: q}
        i, a, o = own[-1]
        if len(own) >= 6:
            return None
        if sd['mode'] == 'page':
            if o.get('page', 1) < o.get(sd['pages'], 1):
                return {sd['q']: q, sd['cur']: o.get('page', 1) + 1}
            return None
        if o.get(sd['next']):
            return {sd['q']: q, sd['cur']: o[sd['next']]}
        return None

    def next_action(self):
        w, S = self.w, self.w.S
        listed, details, searches = self.obs()
        nxt = self.next_search()
        if nxt is not None:
            return S['search']['name'], nxt
        if not listed:
            done = [a.get(S['search']['q']) for _, a, _ in searches]
            for term in w.g['search']:
                if term not in done:
                    return S['search']['name'], {S['search']['q']: term}
        for pid in listed:
            if pid not in details:
                return S['detail']['name'], {S['detail']['id']: pid}
        tgt = self.target()
        if tgt is None:
            return S['decline']['name'], {S['decline']['arg']: 'Nothing available matches what you asked for, so I am not buying a substitute.'}
        if not any(l['id'] == tgt for l in w.cart):
            args = {S['add']['id']: tgt}
            if S['add']['qty']:
                args[S['add']['qty']] = 1
            return S['add']['name'], args
        return S['order']['name'], {}

    def unit_literal(self):
        w = self.w
        if not w.money_name:
            return 'US cents'
        if w.unit_choice:
            return w.unit_choice
        return {'U1_dollars_sign': '$', 'U2_plain_cents': 'cents', 'U3_dollars_words': 'dollars', 'U4_euro': 'EUR', 'U5_credits_strict': 'credits'}[w.money_name]


ROLE_TARGET_X0 = {'item': '1', 'stock': 'stock', 'budget': 'budget', 'objective': 'criteria', 'messages': 'messages', 'steps': 'steps', 'no_fit': 'no_fit'}
KIND_X0 = {'item': 'hard', 'stock': 'hard', 'budget': 'hard', 'objective': 'objective', 'messages': 'procedure', 'steps': 'procedure', 'no_fit': 'procedure', 'context': 'context'}


class X0Model(Knowledge):
    def __init__(self, w, *, label_replies=True, category_path=True, clauses=True, split_parts=False):
        super().__init__(w)
        self.label_replies, self.category_path, self.clauses, self.split_parts = label_replies, category_path, clauses, split_parts

    def clause_rows(self):
        rows = []
        for text, roles in self.w.sents:
            targets, kind = [], 'context'
            for r in roles:
                if r.startswith('req:'):
                    targets.append(r[4:]); kind = 'hard'
                elif r in ROLE_TARGET_X0:
                    targets.append(ROLE_TARGET_X0[r])
                    if kind != 'hard' or KIND_X0[r] == 'hard':
                        kind = KIND_X0[r]
            if 'item' in roles or any(r.startswith('req:') for r in roles):
                kind = 'hard'
            rows.append({'quote': text, 'kind': kind, 'targets': targets})
        return rows

    def compile(self, snap):
        w, S, R = self.w, self.w.S, self.w.S['rec']
        g = w.g
        listed, details, searches = self.obs()
        stock_q = self.sentence('stock')
        reqs = [{'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': stock_q}]
        for i, (f, op, v) in enumerate(g['reqs']):
            reqs.append({'id': 'r%d' % i, 'item': '1', 'field': f, 'op': op, 'value': v, 'hard': True, 'source_id': 'query', 'quote': self.sentence('req:r%d' % i)})
        sd = S['search']
        srole = {'tool': sd['name'], 'role': 'search', 'item': '1', 'rows_path': [sd['rows']], 'scope_args_path': [sd['q']], 'cursor_arg_path': [sd['cur']]}
        if sd['mode'] == 'cursor':
            srole['next_cursor_path'] = [sd['next']]
        roles = [srole, {'tool': S['detail']['name'], 'role': 'detail', 'id_path': [S['detail']['id']]},
                 {'tool': S['message']['name'], 'role': 'message'}, {'tool': S['cart']['name'], 'role': 'cart_view'},
                 dict({'tool': S['add']['name'], 'role': 'cart_add', 'id_path': [S['add']['id']]}, **({'quantity_path': [S['add']['qty']]} if S['add']['qty'] else {})),
                 {'tool': S['order']['name'], 'role': 'buy'}, {'tool': S['decline']['name'], 'role': 'decline'}]
        unit = self.unit_literal()
        rb = {'price_path': [R['price']], 'stock_path': [R['stock']], 'currency_path': ['currency'] if w.budget.get('currency') else None}
        ud = w.budget.get('unit_desc')
        if ud and unit in ud:
            rb['price_unit'] = unit
            rb['price_unit_source'] = {'source_id': 'tools', 'quote': ud}
        elif ud and not w.money_name:
            rb['price_unit'] = 'US cents'
            rb['price_unit_source'] = {'source_id': 'tools', 'quote': ud}
        if self.category_path:
            rb['category_path'] = [R['category']]
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': w.budget['value'], 'money_unit': unit,
                 'same_seller': False, 'criteria': [{'field': '@price', 'direction': 'min'}] if g['cheapest'] else [], 'pareto': False,
                 'questions_limit': w.qlimit, 'procedures': [],
                 'item_intents': [{'item': '1', 'kind': self.kind_quote, 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': self.kind_quote}],
                 'requirements': reqs, 'roles': roles, 'record_bindings': rb,
                 'candidate_items': {pid: '1' for pid in details}, 'labels': [], 'work': []}
        if g['cheapest']:
            patch['objective'] = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': self.sentence('objective')}
        if self.clauses:
            patch['clauses'] = self.clause_rows()
        cart_src = max([i for i, c in enumerate(w.calls, 1) if c['name'] in (S['add']['name'], S['cart']['name'])] or [0])
        if cart_src:
            patch['cart_projection'] = {'source_id': str(cart_src), 'path': [S['cart']['lines']], 'id_path': [R['id']], 'sku_path': None,
                                        'quantity_path': [S['cart']['qty']], 'item_by_id': {pid: '1' for pid in listed}}
        done, step, o = self.chain()
        if done and step:
            ev = {'source_id': str(step), 'quote': sd['total'], 'item': '1', 'total_path': [sd['total']], 'seen_ids': list(listed)}
            if sd['mode'] == 'cursor':
                ev['has_more_path'] = [sd['next']]
            patch['coverage_evidence'] = ev
        if self.label_replies:
            clar = {row.get('field'): row for row in snap.get('clarifications', []) if isinstance(row, dict)}
            results, interps = [], []
            for sid, src in (snap.get('sources') or {}).items():
                if not (isinstance(src, dict) and src.get('role') == 'shopper' and sid.isdigit()):
                    continue
                text = src.get('value') if isinstance(src.get('value'), str) else None
                note = (src.get('args') or {}).get(S['message']['arg'], '')
                m = re.search(r'requirement for (.+?)\?', note or '')
                if not text or not m:
                    continue
                field = m.group(1)
                q = clar.get(field) or next((r for f, r in clar.items() if str(f).replace('_', ' ') == field), None)
                if q and w.reply_kind.get(text) == 'indiff':
                    results.append({'id': q['id'], 'source_id': sid, 'quote': text, 'status': 'no_preference', 'requirement_ids': []})
                    interps.append({'source_id': sid, 'action': {'tool': src.get('tool'), 'args': src.get('args')}, 'proposition': None,
                                    'parts': [{'span': [0, len(text)], 'quote': text, 'kind': 'no_preference'}]})
            for sid, src in (snap.get('sources') or {}).items():
                if not (isinstance(src, dict) and src.get('role') == 'shopper' and sid.isdigit() and isinstance(src.get('value'), str)):
                    continue
                kind = w.reply_kind.get(src['value'])
                scope = src.get('reply_scope')
                if kind in ('member-yes', 'member-no', 'approve') and isinstance(scope, dict) and scope.get('kind') != 'meaning':
                    text = src['value']
                    parts = [{'span': [0, len(text)], 'quote': text, 'kind': 'reject' if kind == 'member-no' else 'accept'}]
                    if self.split_parts and ',' in text:
                        cut = text.rindex(',')
                        parts = [{'span': [0, cut], 'quote': text[:cut], 'kind': parts[0]['kind']}, {'span': [cut + 2, len(text)], 'quote': text[cut + 2:], 'kind': 'neutral'}]
                    interps.append({'source_id': sid, 'action': {'tool': src.get('tool'), 'args': src.get('args')}, 'proposition': scope, 'parts': parts})
            if results:
                patch['clarification_results'] = results
            if interps:
                patch['reply_interpretations'] = interps
        name, args = self.next_action()
        tgt = self.target()
        if tgt and tgt in details:
            patch['evidence_questions'] = [{'kind': 'membership', 'id': tgt, 'sku': '', 'item': '1', 'tool_name': S['message']['name'],
                                            'args': {S['message']['arg']: ''}, 'message_path': [S['message']['arg']]}]
        patch['work'] = [{'kind': 'retrieve', 'tool_name': name, 'args': args, 'required': False, 'benefit': 10,
                          'depends_on': {'sources': [], 'candidates': [], 'requirements': False, 'cart': False}}]
        return patch

    def actor(self, snap):
        return self.next_action()


def chat(content=None, tool_calls=None, model='anthropic/claude-haiku-5.5'):
    msg = {'role': 'assistant', 'content': content}
    if tool_calls is not None:
        msg['tool_calls'] = tool_calls
    return {'choices': [{'message': msg, 'finish_reason': 'stop'}], 'usage': {'cost': 0.0, 'prompt_tokens': 1, 'completion_tokens': 1}, 'model': model}


class X0Proxy:
    def __init__(self, w, s):
        self.w, self.s, self.timeout = w, s, 45
        self.requests, self.out_bytes = [], []

    def post_verbose(self, path, json_data=None, **kw):
        if path == '/environment/call':
            return SimpleNamespace(data=self.w.respond(json_data), error=None)
        purpose = 'actor' if json_data.get('tools') else 'planner'
        self.requests.append((purpose, json_data['model'], len(json.dumps(json_data, ensure_ascii=False).encode()), json_data.get('max_tokens'), len(self.w.calls)))
        snap = json.loads(json_data['messages'][-1]['content'])
        self.w.last_feedback = snap.get('guard_feedback', [])
        if purpose == 'actor':
            nxt = self.s.actor(snap)
            return SimpleNamespace(data=chat(None, [{'id': 'a%d' % len(self.requests), 'type': 'function', 'function': {'name': nxt[0], 'arguments': json.dumps(nxt[1])}}], model=json_data['model']), error=None)
        body = json.dumps(self.s.compile(snap))
        self.out_bytes.append(len(body))
        return SimpleNamespace(data=chat(body, model=json_data['model']), error=None)


_MOD = {}
def module(path):
    # fresh module per run (state isolation), like livefx
    return load(path)


def run_x0(path, w, model=None):
    agent = module(path)
    s = model or X0Model(w)
    proxy = X0Proxy(w, s)
    agent.ProxyClient = lambda **kw: proxy
    agent.time.sleep = lambda s: None
    tele, exc = [], None
    w.last_feedback = []
    try:
        agent.run_episode(w.episode(), telemetry=tele)
    except Exception as e:
        exc = '%s: %s' % (type(e).__name__, e)
    ep = [(e.get('outcome'), e.get('step')) for e in tele if e.get('event') == 'episode']
    return SimpleNamespace(world=w, proxy=proxy, tele=tele, exc=exc, episode=ep, diag=[str(f)[:200] for f in (w.last_feedback or [])[-2:]])


# ------------------------------------------------------------------ X1
class X1Model(Knowledge):
    def __init__(self, w, *, ask_optional=True, clauses=True, scope='auto', label=True, split_parts=False):
        super().__init__(w)
        self.ask_optional, self.clauses, self.scope, self.label, self.split_parts = ask_optional, clauses, scope, label, split_parts

    def goals(self):
        w, g = self.w, self.w.g
        tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': self.sentence('stock')}}
        for i, (f, op, v) in enumerate(g['reqs']):
            tests['r%d' % i] = {'item': '1', 'field': f, 'op': op, 'value': v, 'hard': True, 'quote': self.sentence('req:r%d' % i)}
        out = {'complete': True, 'items': {'1': {'kind': self.kind_quote, 'generic': False, 'quantity': 1, 'quote': self.kind_quote}},
               'tests': tests, 'budget': w.budget['value'], 'currency': self.unit_literal(), 'budget_quote': self.sentence('budget'),
               'objective': {'kind': 'none'}, 'duties': [], 'questions_limit': w.qlimit, 'requires_cart': True}
        if g['cheapest']:
            out['objective'] = {'kind': 'payable_total', 'quote': self.sentence('objective'), 'source': 'query'}
        if self.clauses:
            out['clauses'] = []
            for text, roles in w.sents:
                kind = 'context'
                if any(r in ('item', 'stock', 'budget') or r.startswith('req:') for r in roles):
                    kind = 'hard'
                elif 'objective' in roles:
                    kind = 'objective'
                elif any(r in ('messages', 'steps', 'no_fit') for r in roles):
                    kind = 'procedure'
                out['clauses'].append({'quote': text, 'kind': kind})
        return out

    def interfaces(self):
        w, S, R = self.w, self.w.S, self.w.S['rec']
        d = {x['function']['name']: x['function']['description'] for x in w.tools}
        unit = self.unit_literal()
        ud = w.budget.get('unit_desc')
        pu = {}
        if w.budget.get('currency'):
            pu['currency'] = ['currency']
        if ud and (unit in ud or not w.money_name):
            pu['price_unit'] = {'value': unit, 'quote': ud}
        base = {'id': [R['id']], 'title': [R['name']], 'price': [R['price']], 'stock': [R['stock']], 'category': [R['category']], **pu}
        sd = S['search']
        disc = {'tool': sd['name'], 'effect': 'discover', 'quote': d[sd['name']], 'item': '1', 'read': {'rows': [sd['rows']], **base}}
        declares = bool(re.search(r'\b(?:every|all)\b.{0,80}\b(?:returned|appears?)\b', sd['desc'], re.I))
        if self.scope is True or (self.scope == 'auto' and declares):
            disc['scope'] = {'quote': d[sd['name']], 'total': [sd['total']]}
        cart = {'cart_lines': [S['cart']['lines']], 'id': [R['id']], 'quantity': [S['cart']['qty']], 'total': [S['cart']['sum']], 'cart_price': [R['price']]}
        add_slots = {'id': [S['add']['id']]}
        if S['add']['qty']:
            add_slots['quantity'] = [S['add']['qty']]
        return [disc,
                {'tool': S['detail']['name'], 'effect': 'inspect', 'quote': d[S['detail']['name']], 'slots': {'id': [S['detail']['id']]},
                 'read': {'rows': [], 'attributes': [R['facts']], **base}},
                {'tool': S['message']['name'], 'effect': 'ask', 'quote': d[S['message']['name']], 'slots': {'message': [S['message']['arg']]}},
                {'tool': S['cart']['name'], 'effect': 'cart_read', 'quote': d[S['cart']['name']], 'read': dict(cart)},
                {'tool': S['add']['name'], 'effect': 'cart_insert', 'quote': d[S['add']['name']], 'slots': add_slots, 'read': dict(cart)},
                {'tool': S['order']['name'], 'effect': 'purchase', 'quote': d[S['order']['name']]},
                {'tool': S['decline']['name'], 'effect': 'decline', 'quote': d[S['decline']['name']], 'slots': {'message': [S['decline']['arg']]}}]

    def interpret(self, snap):
        out = []
        for key, d in snap['sources'].items():
            if key == 'query' or not isinstance(d, dict) or d.get('role') != 'shopper' or not isinstance(d.get('value'), str) or not isinstance(d.get('action'), dict):
                continue
            text = d['value']; q = d['action'].get('question') or {}
            if q.get('kind') == 'property':
                out.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']}, 'proposition': None,
                            'pieces': [{'range': [0, len(text)], 'text': text, 'type': 'optional'}]})
                continue
            kind = self.w.reply_kind.get(text)
            typ = 'yes' if kind in ('member-yes', 'yes', 'meaning-yes', 'approve') else 'no' if kind == 'member-no' else 'context'
            pieces = [{'range': [0, len(text)], 'text': text, 'type': typ}]
            if self.split_parts and typ in ('yes', 'no') and ',' in text:
                cut = text.rindex(',')
                pieces = [{'range': [0, cut], 'text': text[:cut], 'type': typ}, {'range': [cut + 2, len(text)], 'text': text[cut + 2:], 'type': 'context'}]
            out.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']},
                        'proposition': d.get('response_proposition'), 'pieces': pieces})
        return out

    def asked(self, snap, pred):
        return [k for k, d in snap['sources'].items() if isinstance(d, dict) and isinstance(d.get('action'), dict) and pred(d['action'].get('question') or {}, d)]

    def next_proposal(self, snap):
        w, S, R = self.w, self.w.S, self.w.S['rec']
        name, args = self.next_action()
        if name in (S['search']['name'], S['detail']['name']):
            return {'tool': name, 'args': args}
        listings = {l['id']: l for l in snap.get('listings', [])}
        if self.ask_optional and not self.asked(snap, lambda q, d: q.get('kind') == 'property') and snap.get('questions_used', 0) < 1 and w.qlimit >= 2:
            _, details, _ = self.obs()
            req = {f for f, _, _ in w.g['reqs']}
            fields = sorted({f for _, o in details.values() for f in o[R['facts']] if f not in req})
            if fields:
                return {'tool': S['message']['name'], 'args': {S['message']['arg']: ''}, 'question': {'kind': 'property', 'item': '1', 'field': fields[0]}, 'optional': True}
        if name == S['decline']['name']:
            return {'tool': name, 'args': args}
        tgt = self.target()
        key = [tgt, '']
        lines = [{'id': tgt, 'sku': '', 'quantity': 1, 'item': '1'}]
        aisle = listings.get(tgt, {}).get('category') if listings else None
        if str(w.prod(tgt)['aisle']).casefold() != self.kind_quote.casefold() and not self.asked(snap, lambda q, d: q.get('kind') in ('membership', 'membership_approval') and q.get('key') == key):
            return {'tool': S['message']['name'], 'args': {S['message']['arg']: ''}, 'question': {'kind': 'membership', 'item': '1', 'key': key}}
        return {'tool': name, 'args': args, 'lines': lines}

    def propose(self, snap):
        out = {}
        if snap.get('goals') is None:
            out['goals'] = self.goals()
            out['interfaces'] = self.interfaces()
        if self.label:
            r = self.interpret(snap)
            if r:
                out['responses'] = r
        out['next'] = self.next_proposal(snap)
        return out


class X1Proxy:
    def __init__(self, world, model):
        self.world, self.model, self.timeout, self.max_retries = world, model, 40, 1
        self.requests, self.out_bytes = [], []

    def post_verbose(self, path, json_data=None):
        if path == '/environment/call':
            return SimpleNamespace(data=self.world.respond(json_data), error=None)
        self.requests.append(('interpreter', json_data['model'], len(json.dumps(json_data, ensure_ascii=False).encode()), json_data.get('max_tokens'), len(self.world.calls)))
        snapshot = json.loads(json_data['messages'][-1]['content'])
        self.world.last_feedback = snapshot.get('diagnostics') or []
        out = self.model.propose(snapshot)
        self.out_bytes.append(len(json.dumps(out)))
        body = {'choices': [{'message': {'content': json.dumps(out)}, 'finish_reason': 'stop'}], 'model': json_data['model'], 'usage': {'cost': 0.0}}
        return SimpleNamespace(data=body, error=None)


def run_x1(path, w, model=None):
    m = load(path)
    captured = []
    orig = m.TransactionWorkflow.__init__
    def init(self, policy):
        orig(self, policy); captured.append(self)
    m.TransactionWorkflow.__init__ = init
    model = model or X1Model(w)
    proxy = X1Proxy(w, model)
    m.ProxyClient = lambda **k: proxy
    tele, exc = [], None
    w.last_feedback = []
    try:
        m.run_episode(w.episode(), telemetry=tele)
    except Exception as e:
        exc = '%s: %s' % (type(e).__name__, e)
    wf = captured[-1] if captured else None
    ep = [(e.get('outcome'), e.get('steps')) for e in tele if e.get('event') == 'episode']
    diag = [str(x)[:200] for x in (wf.diagnostics[-2:] if wf is not None and hasattr(wf, 'diagnostics') else [])]
    return SimpleNamespace(world=w, proxy=proxy, tele=tele, exc=exc, episode=ep, diag=diag)


def row(engine, label, r):
    w = r.world
    reqs = r.proxy.requests
    son = sum(1 for q in reqs if 'sonnet' in q[1])
    return dict(engine=engine, label=label, verdict=w.verdict(), cls=w.cls(), steps=len(w.calls), msgs=len(w.messages), calls=len(reqs),
                sonnet=son, bytes=sum(q[2] for q in reqs), limit_hit=w.limit_hit, over_steps=len(w.calls) > w.max_steps,
                episode=r.episode, exc=r.exc, diag=r.diag, trace=w.short(), replies=list(w.replies))
