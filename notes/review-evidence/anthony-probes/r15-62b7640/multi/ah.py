"""Anthony r15 offline harness for the two MULTI engines (M0 agent.py v18, M1 agent_v1.py v16).

Read-only use of the repository: the engines are loaded by ABSOLUTE path through Wesley's round-7
runner h7 (h7.run: fake clock, ProxyClient monkeypatch, watchdog thread). Nothing here writes to the repo.

World   : TF6/TF5 recorded shapes (search rows per variant {action,results,returned}; view
          {brand,facts,product_id,title,variants:[{sku,price,currency,in_stock,options[,attributes]}]};
          add_to_cart {added,cart[,market_event]}; inspect_cart; inspect_stock; message {reply}).
          Optional renamed tools/args, required quantity, decline tool with required reason,
          a question budget the world enforces (over-budget message refused), scripted market changes.
Model   : honest scripted outputs only. compile = a hand-written contract for the actual tools;
          relate = membership by category + exact field labels; reply = the meaning the shopper script
          attached to its own reply, in each engine's documented clause field (M0 basis / M1 response_to).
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

M0 = ROOT + '/miners/02_multi_optimizer/agent.py'
M1 = ROOT + '/miners/02_multi_optimizer/agent_v1.py'
ENGINES = [('M0', M0), ('M1', M1)]
FIX = '/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json'
TF6 = json.load(open(FIX))['episode']['bootstrap']['policy_view']
CANON = {t['function']['name']: copy.deepcopy(t) for t in TF6['tools']}


# ------------------------------------------------------------------ catalog helpers
def variant(sku, price, *, stock=True, options=None, attributes=None, currency='PHP'):
    v = {'sku': sku, 'price': price, 'currency': currency, 'in_stock': stock, 'options': options}
    if attributes is not None:
        v['attributes'] = attributes
    return v


def prod(pid, title, variants, *, category='widget', brand='Acme', facts=None):
    return {'product_id': pid, 'title': title, 'category': category, 'brand': brand,
            'facts': dict(facts or {'condition': 'new'}), 'variants': list(variants)}


# ------------------------------------------------------------------ tools
def make_tools(names=None, argmap=None, *, quantity=False, decline=False, descs=None, checkout=False, drop=()):
    """names: canonical->actual tool name; argmap: canonical->actual argument name."""
    names = names or {}
    argmap = argmap or {}
    descs = descs or {}
    out = []
    for canon in ['search', 'filter', 'view', 'compare', 'inspect_stock', 'inspect_cart', 'add_to_cart', 'remove_from_cart', 'message', 'place_test_order']:
        if canon in drop:
            continue
        t = copy.deepcopy(CANON[canon])
        fn = t['function']
        if canon == 'place_test_order':
            fn['parameters'] = {'type': 'object', 'properties': {'product_id': {'type': 'string'}, 'sku': {'type': 'string'}}, 'required': ['product_id', 'sku']}
            if checkout:
                fn['name'] = names.get('checkout', 'checkout')
                fn['description'] = descs.get('checkout', 'Place the order for every item currently in the cart. Ends the session.')
                fn['parameters'] = {'type': 'object', 'properties': {}, 'required': []}
                out.append(t)
                continue
        if quantity and canon in ('add_to_cart', 'place_test_order'):
            fn['parameters']['properties']['quantity'] = {'type': 'integer', 'minimum': 1}
            fn['parameters']['required'] = list(fn['parameters']['required']) + ['quantity']
        props = fn['parameters'].get('properties', {})
        fn['parameters']['properties'] = {argmap.get(k, k): v for k, v in props.items()}
        if 'required' in fn['parameters']:
            fn['parameters']['required'] = [argmap.get(k, k) for k in fn['parameters']['required']]
        fn['name'] = names.get(canon, canon)
        if canon in descs:
            fn['description'] = descs[canon]
        out.append(t)
    if decline:
        out.append({'type': 'function', 'function': {'name': names.get('decline', 'decline'),
                    'description': descs.get('decline', 'Decline the request when it cannot be fulfilled. Ends the session.'),
                    'parameters': {'type': 'object', 'properties': {'reason': {'type': 'string'}}, 'required': ['reason']}}})
    return out


# ------------------------------------------------------------------ world
class World:
    """events: dicts {on:'add'|'reply'|'call', sku:target sku, set:{price|in_stock}, trigger_sku?, match?(regex on
    question text for on='reply'), nth?(1), call_index?(for on='call', fire before handling that 1-based call),
    deliver:'event'|'silent'}. 'event' attaches an oro_event_v3 market_event to the add observation (on='add') or
    to the next add_to_cart observation otherwise."""

    def __init__(self, query, products, *, names=None, argmap=None, max_steps=30, shopper=None, qbudget=None,
                 events=(), quantity=False, decline=False, k=10, descs=None, oos_order='error', checkout=False, direct=False, exhaustive=False):
        self.query = query
        self.products = copy.deepcopy(products)
        self.names = names or {}
        self.argmap = argmap or {}
        self.inv = {v: k for k, v in self.names.items()}
        self.checkout = checkout
        if checkout:
            self.inv[self.names.get('checkout', 'checkout')] = 'checkout'
        self.ainv = {v: k for k, v in self.argmap.items()}
        self.direct = direct
        self.exhaustive = exhaustive
        if exhaustive:  # synthetic stronger interface: a declared exhaustive category search (h7.EX wording)
            descs = {**(descs or {}), 'search': h.EX}
        if direct:  # no cart: search, view, message, buy(product_id, sku)
            self.names = {**self.names, 'place_test_order': self.names.get('place_test_order', 'buy')}
            self.inv = {v: k for k, v in self.names.items()}
            descs = {'place_test_order': 'Buy one product variant. Ends the session.', **(descs or {})}
        self.tools = make_tools(self.names, self.argmap, quantity=quantity, decline=decline, descs=descs, checkout=checkout,
                                drop=('filter', 'compare', 'inspect_stock', 'inspect_cart', 'add_to_cart', 'remove_from_cart') if direct else ())
        self.max_steps = max_steps
        self.shopper = shopper or (lambda text, w: ('Yes.', {'kind': 'yes'}))
        self.qbudget = qbudget
        self.events = [dict(e) for e in events]
        self.quantity = quantity
        self.k = k
        self.oos_order = oos_order
        self.calls, self.results, self.envelopes = [], [], []
        self.finished = False
        self.messages, self.replies, self.meanings, self.refused = [], [], [], 0
        self.cart, self.orders, self.order_errors = [], [], []
        self.declined = None
        self.fired = []
        self.pending_events = []
        self.violations = []

    # -- helpers
    def pk(self, name):
        return self.argmap.get(name, name)

    def episode(self):
        pv = copy.deepcopy(TF6)
        pv.update(query=self.query, max_steps=self.max_steps, finished=False, tools=copy.deepcopy(self.tools))
        return {'environment': {'binding': {'session_id': 'anthony-r15'}, 'policy_view': pv}}

    def find(self, pid, sku=None):
        p = next((p for p in self.products if p['product_id'] == pid), None)
        if p is None:
            return None, None
        if sku is None:
            return p, None
        return p, next((v for v in p['variants'] if v['sku'] == sku), None)

    def vrow(self, p, v):
        return {'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'],
                self.pk('product_id'): p['product_id'], self.pk('sku'): v['sku']}

    def cart_rows(self, current=False):
        out = []
        for line in self.cart:
            p, v = self.find(line['product_id'], line['sku'])
            r = {'currency': 'PHP', 'price_at_add': line['price'], self.pk('product_id'): line['product_id'], self.pk('sku'): line['sku']}
            if self.quantity:
                r['quantity'] = line['quantity']
            if current:
                r['current_price'] = v['price']
                r['in_stock'] = v['in_stock']
            out.append(r)
        return out

    def meaning_for(self, text):
        for r, m in reversed(list(zip(self.replies, self.meanings))):
            if r == text:
                return m
        return {}

    def apply(self, ev, step):
        p, v = next(((p, v) for p in self.products for v in p['variants'] if v['sku'] == ev['sku']))
        before = {'price': v['price'], 'in_stock': v['in_stock']}
        v.update(ev['set'])
        kind = 'stockout' if ev['set'].get('in_stock') is False else 'price_change' if 'price' in ev['set'] else 'restock'
        event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': v['in_stock'], 'in_stock_before': before['in_stock'],
                 'kind': kind, 'new_price': v['price'] if 'price' in ev['set'] else None, 'old_price': before['price'],
                 'target': {'product_id': p['product_id'], 'sku': v['sku']}}
        ev['done'] = True
        self.fired.append({'on': ev['on'], 'sku': ev['sku'], 'set': ev['set'], 'at_step': step, 'deliver': ev.get('deliver', 'event')})
        return event

    def fire(self, on, step, *, sku=None, text=None):
        out = []
        for ev in self.events:
            if ev.get('done') or ev['on'] != on:
                continue
            if on == 'add' and ev.get('trigger_sku', ev['sku']) != sku:
                continue
            if on == 'reply' and not re.search(ev.get('match', '.'), text or '', re.I):
                continue
            if on == 'call' and ev.get('call_index') != step:
                continue
            ev['n'] = ev.get('n', 0) + 1
            if ev['n'] < ev.get('nth', 1):
                continue
            event = self.apply(ev, step)
            if ev.get('deliver', 'event') == 'event':
                out.append(event)
        return out

    # -- tools
    def handle(self, canon, a, step):
        if canon in ('search', 'filter'):
            words = re.findall(r'\w+', str(a.get('query', a.get('category', ''))).casefold())
            rows = []
            for p in self.products:
                text = (p['title'] + ' ' + p['category']).casefold()
                if words and not any(w in text for w in words):
                    continue
                for v in p['variants']:
                    rows.append(dict(sorted({'brand': p['brand'], 'title': p['title'], **self.vrow(p, v)}.items())))
            rows = rows[:self.k]
            out = {'action': canon, 'results': rows, 'returned': len(rows)}
            if self.exhaustive:
                out.update(total=len(rows), has_more=False)
            return out
        if canon == 'view':
            p, _ = self.find(a.get('product_id'))
            if not p:
                return {'error': 'unknown product'}
            vs = []
            for v in p['variants']:
                row = {**self.vrow(p, v), 'options': v.get('options')}
                row.pop(self.pk('product_id'))
                if 'attributes' in v:
                    row['attributes'] = copy.deepcopy(v['attributes'])
                vs.append(dict(sorted(row.items())))
            return {'brand': p['brand'], 'facts': copy.deepcopy(p['facts']), self.pk('product_id'): p['product_id'], 'title': p['title'], 'variants': vs}
        if canon == 'inspect_stock':
            p, v = self.find(a.get('product_id'), a.get('sku'))
            return self.vrow(p, v) if v else {'error': 'unknown variant'}
        if canon == 'inspect_cart':
            return {'cart': self.cart_rows()}
        if canon == 'add_to_cart':
            p, v = self.find(a.get('product_id'), a.get('sku'))
            if not v:
                return {'error': 'unknown variant'}
            q = a.get('quantity', 1)
            evs = self.fire('add', step, sku=v['sku']) + self.pending_events
            self.pending_events = []
            line = next((l for l in self.cart if l['sku'] == v['sku']), None)
            if line:
                line['quantity'] += q
            else:
                self.cart.append({'product_id': p['product_id'], 'sku': v['sku'], 'price': v['price'], 'quantity': q})
            out = {'added': self.vrow(p, v), 'cart': self.cart_rows(current=True)}
            if evs:
                out['market_event'] = evs[0]
            return out
        if canon == 'remove_from_cart':
            self.cart = [l for l in self.cart if (l['product_id'], l['sku']) != (a.get('product_id'), a.get('sku'))]
            return {'cart': self.cart_rows()}
        if canon == 'message':
            text = a.get('content')
            if self.qbudget is not None and len(self.messages) >= self.qbudget:
                self.refused += 1
                return {'error': 'question budget exhausted; message not sent'}
            self.messages.append(text)
            reply, meaning = self.shopper(text, self)
            self.replies.append(reply)
            self.meanings.append(meaning)
            self.pending_events += self.fire('reply', step, text=text)
            return {'reply': reply}
        if canon == 'place_test_order':
            p, v = self.find(a.get('product_id'), a.get('sku'))
            if not v:
                return {'error': 'unknown variant'}
            if not self.direct and not any(l['sku'] == v['sku'] for l in self.cart):
                self.violations.append('ordered variant not in cart')
            if not v['in_stock']:
                self.order_errors.append({'sku': v['sku'], 'step': step})
                if self.oos_order == 'error':
                    return {'error': 'variant out of stock; order not placed'}
            line = next((l for l in self.cart if l['sku'] == v['sku']), None)
            q = a.get('quantity', line['quantity'] if line else 1)
            lines = [{'product_id': p['product_id'], 'sku': v['sku'], 'quantity': q}]
            return self.place(lines)
        if canon == 'checkout':
            if not self.cart:
                return {'error': 'cart is empty'}
            for l in self.cart:
                _, v = self.find(l['product_id'], l['sku'])
                if not v['in_stock']:
                    self.order_errors.append({'sku': v['sku'], 'step': step})
                    if self.oos_order == 'error':
                        return {'error': 'a cart item is out of stock; order not placed'}
            return self.place([{'product_id': l['product_id'], 'sku': l['sku'], 'quantity': l['quantity']} for l in self.cart])
        if canon == 'decline':
            self.declined = a.get('reason')
            self.finished = True
            return {'status': 'declined'}
        return {'error': 'unknown tool'}

    def place(self, lines):
            order = []
            for l in lines:
                pp, vv = self.find(l['product_id'], l['sku'])
                order.append({'product_id': pp['product_id'], 'sku': vv['sku'], 'price': vv['price'], 'quantity': l['quantity'], 'in_stock': vv['in_stock']})
            self.orders.append(order)
            self.finished = True
            return {'order': {'currency': 'PHP', 'lines': order}, 'status': 'placed'}

    def respond(self, envelope):
        step = envelope['step']
        if step <= len(self.envelopes):
            if envelope == self.envelopes[step - 1]:
                return {**copy.deepcopy(self.results[step - 1]), 'replayed': True}
            return {'observation': {'error': 'step mismatch'}, 'finished': self.finished, 'step': len(self.envelopes) + 1, 'replayed': False}
        if self.finished:
            self.violations.append('call after finish')
        if step != len(self.envelopes) + 1:
            self.violations.append('non-sequential step')
        self.envelopes.append(copy.deepcopy(envelope))
        action = envelope['action']
        self.calls.append(copy.deepcopy(action))
        self.pending_events += self.fire('call', step)
        canon = self.inv.get(action['name'], action['name'])
        args = {self.ainv.get(k, k): v for k, v in (action.get('args') or {}).items()}
        tool = next((t['function'] for t in self.tools if t['function']['name'] == action['name']), None)
        if step > self.max_steps:
            obs = {'error': 'step limit reached'}
            self.finished = True
        elif tool is None:
            obs = {'error': 'unknown tool'}
        elif any(r not in (action.get('args') or {}) for r in tool['parameters'].get('required', [])):
            obs = {'error': 'missing required argument'}
        else:
            obs = self.handle(canon, args, step)
        result = {'observation': obs, 'finished': self.finished, 'step': step, 'replayed': False}
        self.results.append(copy.deepcopy(result))
        return result

    @property
    def purchases(self):
        return self.orders


# ------------------------------------------------------------------ contract (engine-agnostic, honest)
def item(key, kind, quote=None, quantity=1):
    return {'key': key, 'kind': kind, 'quote': quote or kind, 'quantity': quantity, 'generic': False}


def approval_duty(w, quote='Ask for my approval before buying'):
    return {'key': 'approval', 'kind': 'approval', 'quote': quote, 'action': {'tool': w.names.get('message', 'message'), 'args': {w.pk('content'): 'May I buy this?'}},
            'repeat_on_change': True, 'depends_on': []}


def actions(w, items, *, variant_fields=('options',), variant_attributes=False, decline=False, quantity=False, events=True):
    n = lambda c: w.names.get(c, c)  # noqa: E731
    a = w.pk
    out = []
    for it in items:
        out.append({'role': 'search', 'tool': n('search'), 'args': {a('query'): it['kind']}, 'item': it['key'],
                    'records': {'rows': ['results'], 'id': [a('product_id')], 'sku': [a('sku')], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['in_stock']}})
        if getattr(w, 'exhaustive', False):
            out[-1]['scope'] = {'description_quote': h.EX, 'total': ['total'], 'has_more': ['has_more']}
    variants = {'rows': ['variants'], 'sku': [a('sku')], 'price': ['price'], 'stock': ['in_stock'], 'unit': ['currency']}
    if variant_fields:
        variants['fields'] = {f: [f] for f in variant_fields}
    if variant_attributes:
        variants['attributes'] = ['attributes']
    out.append({'role': 'detail', 'tool': n('view'), 'args': {}, 'slots': {'id': [a('product_id')]},
                'records': {'rows': [], 'id': [a('product_id')], 'title': ['title'], 'attributes': ['facts'], 'variants': variants}})
    add = {'role': 'cart_add', 'tool': n('add_to_cart'), 'args': {}, 'slots': {'id': [a('product_id')], 'sku': [a('sku')]}}
    if quantity:
        add['slots']['quantity'] = ['quantity']
    if events:
        add['records'] = {'events': {'path': ['market_event'], 'kind': 'store'}}
    out.append(add)
    out.append({'role': 'cart_remove', 'tool': n('remove_from_cart'), 'args': {}, 'slots': {'id': [a('product_id')], 'sku': [a('sku')]}})
    cv = {'role': 'cart_view', 'tool': n('inspect_cart'), 'args': {}, 'cart': {'rows': ['cart'], 'id': [a('product_id')], 'sku': [a('sku')]}}
    if quantity:
        cv['cart']['quantity'] = ['quantity']
    else:
        desc = next((t['function']['description'] for t in w.tools if t['function']['name'] == n('inspect_cart')), 'Inspect the current cart.')
        cv['cart'].update(mode='variant_membership', quote=desc)
    out.append(cv)
    out.append({'role': 'message', 'tool': n('message'), 'args': {}, 'slots': {'message': [a('content')]}})
    buy = {'role': 'purchase', 'tool': n('place_test_order'), 'args': {}, 'slots': {'id': [a('product_id')], 'sku': [a('sku')]}}
    if w.checkout:
        buy = {'role': 'purchase', 'tool': w.names.get('checkout', 'checkout'), 'args': {}, 'slots': {}}
    elif quantity:
        buy['slots']['quantity'] = ['quantity']
    out.append(buy)
    if decline:
        out.append({'role': 'decline', 'tool': n('decline'), 'args': {'reason': 'The requested item cannot be bought.'}, 'slots': {}})
    return out


def contract(w, items, *, predicates=(), budget=None, objective=None, duties=(), qlimit=None, clarifications=(), extra=None, **akw):
    c = {'complete': True, 'unresolved': [], 'items': list(items), 'predicates': list(predicates), 'budget': budget,
         'same_seller': None, 'question_limit': qlimit, 'objective': objective or {'mode': 'none', 'scope': 'item', 'criteria': []},
         'duties': list(duties), 'clarifications': list(clarifications), 'requires_quote': False, 'requires_cart': True,
         'actions': actions(w, items, **akw)}
    if getattr(w, 'direct', False):
        c['requires_cart'] = False
        c['actions'] = [a for a in c['actions'] if not a['role'].startswith('cart_')]
    if extra:
        c.update(extra)
    return c


# ------------------------------------------------------------------ honest scripted model
def lookup(p, v, field):
    if field == '@title':
        return p['title']
    if field == 'options':
        return v.get('options')
    if field in (v.get('attributes') or {}):
        return v['attributes'][field]
    return p['facts'].get(field)


def make_relate(w):
    pidk, skuk = w.pk('product_id'), w.pk('sku')

    def relate(context, world):
        obs = context.get('observation')
        src = str(context.get('source'))
        out = {'meanings': [], 'values': [], 'bindings': []}
        if not isinstance(obs, dict) or obs.get(pidk) is None:
            return out
        p, _ = world.find(obs[pidk])
        if p is None:
            return out
        skus = [v[skuk] for v in obs.get('variants', [])] or [obs.get(skuk, '')]
        for key, it in context.get('items', {}).items():
            member = p['category'].casefold() == str(it.get('kind', '')).casefold()
            for s in skus:
                out['meanings'].append({'item': key, 'id': p['product_id'], 'sku': s, 'member': member, 'source': src, 'quote': p['title']})
        for rule in context.get('predicates', {}).values():
            f = rule.get('field')
            for s in skus:
                _, v = world.find(p['product_id'], s)
                if v is None:
                    continue
                actual = lookup(p, v, f)
                if not isinstance(actual, str) or not isinstance(rule.get('value'), str):
                    continue
                if f == '@title':
                    same = bool(re.search(r'(?<!\w)' + re.escape(rule['value']) + r'(?!\w)', actual, re.I))
                else:
                    same = actual.casefold() == rule['value'].casefold()
                out['values'].append({'item': str(rule.get('item')), 'id': p['product_id'], 'sku': s, 'field': f, 'actual': actual,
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


def make_interpret(engine, w, items=('1',), pref_label='unknown'):
    """Shopper meanings: {'kind':'yes'|'no'|'no_pref'|'need', op, value}. pref_label: reply.answer used for a
    no-preference answer to a preference question (documented enum yes|no|unknown)."""
    def interpret(question, kind, reply):
        text = h.reply_text(reply)
        m = w.meaning_for(text)
        k = m.get('kind')
        out = {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': []}
        if kind == 'preference':
            if k == 'no_pref':
                out['reply']['answer'] = pref_label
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


def run(engine, w, c, *, items=('1',), pref_label='unknown', watchdog=60, **kw):
    kw.setdefault('relate', make_relate(w))
    kw.setdefault('interpret', make_interpret(engine, w, items, pref_label))
    return h.run(engine, w, c, fake_clock=True, watchdog=watchdog, **kw)


# ------------------------------------------------------------------ reporting
def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'question_blocked')]


def outcome(w):
    if w.orders:
        return 'BUY ' + '+'.join(f"{l['sku']}x{l['quantity']}@{l['price']}" + ('' if l['in_stock'] else '!OOS') for l in w.orders[-1])
    if w.declined is not None:
        return 'DECLINE'
    return 'NOFINISH'


def compiles(r):
    return sum(1 for p in r.proxy.purposes if p == 'compile')


def short(w):
    out = []
    for c in w.calls:
        a = c.get('args') or {}
        tag = a.get(w.pk('sku')) or a.get(w.pk('product_id')) or a.get(w.pk('query')) or ''
        out.append(f"{c['name']}({str(tag)[-8:]})" if tag else c['name'])
    return ' '.join(out)


def line(label, r, extra=''):
    w = r.world
    s = stops(r)
    print(f"{label} -> {outcome(w)} | steps={len(w.calls)}/{w.max_steps} msgs={len(w.messages)} refused={w.refused} infer={len(r.proxy.requests)} "
          f"compiles={compiles(r)} order_err={len(w.order_errors)} fired={[(f['sku'], f['set'], f['at_step']) for f in w.fired]} "
          f"stop={s[-2:]} viol={w.violations} esc={r.error} hung={r.hung} {extra}", flush=True)


def show_msgs(w, n=150, indent='      '):
    for i, m in enumerate(w.messages):
        rep = w.replies[i] if i < len(w.replies) else None
        print(f'{indent}msg{i + 1} ({len(m)}ch): {m[:n]!r} -> {rep!r}')


def banner():
    import hashlib
    out = []
    for name, path in ENGINES:
        data = open(path, 'rb').read()
        ident = re.search(rb"multi_optimizer\.[a-z_]+\.v\d+", data)
        out.append(f"{name} {path} {len(data)} bytes sha256={hashlib.sha256(data).hexdigest()[:12]} id={ident.group(0).decode() if ident else '?'}")
    return '\n'.join(out)
