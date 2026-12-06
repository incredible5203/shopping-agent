"""Anthony's X0 harness: public-shaped (TF6 schema) worlds with a scripted planner/actor.

* The agent is loaded by ABSOLUTE path; `src.agent.proxy_client` is the offline stub in ./stub.
* Tool schemas are the recorded public TF6 tools (optionally renamed / re-argued).
* search returns only {action, results, returned} (top-k, no total/complete).
* The scripted model stands in for a competent LLM: it compiles the stated request, binds roles to
  the supplied tool names/args, records actual shopper answers as sourced requirements, and proposes
  the obvious next action from OBSERVED state only.  It never sees hidden needs.  Property questions
  come from the agent runtime (schedule_observed_question) unless `model_asks` is set.
* The world grades the finish against its full truth (hidden needs, current stock/price, quantity).
"""
import importlib.util, sys, os, json, copy, re
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'stub'))
AGENT = '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'
TF6 = '/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json'
for _k in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
    os.environ.pop(_k, None)

_MOD = None


def load():
    global _MOD
    if _MOD is None:
        spec = importlib.util.spec_from_file_location('x0_anthony_under_review', AGENT)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _MOD = mod
    return _MOD


def tf6_tools():
    return copy.deepcopy(json.load(open(TF6))['episode']['bootstrap']['policy_view']['tools'])


def chat(content=None, tool_calls=None, model='anthropic/claude-haiku-5.5'):
    msg = {'role': 'assistant', 'content': content}
    if tool_calls is not None:
        msg['tool_calls'] = tool_calls
    return {'choices': [{'message': msg, 'finish_reason': 'stop'}],
            'usage': {'cost': 0.0001, 'prompt_tokens': 1, 'completion_tokens': 1}, 'model': model}


def webcams():
    """Default catalogue: three in-budget webcams + one over budget.  Only `facts` differ."""
    return [
        {'product_id': 'w1', 'title': 'Webcam HD 1080p USB', 'brand': 'Acme', 'facts': {'condition': 'new', 'microphone': 'none', 'mount': 'clip'},
         'variants': [{'sku': 'w1-a', 'price': 1500, 'currency': 'PHP', 'in_stock': True, 'options': 'black'}]},
        {'product_id': 'w2', 'title': 'Webcam Pro 1080p', 'brand': 'Acme', 'facts': {'condition': 'new', 'microphone': 'built-in', 'mount': 'clip'},
         'variants': [{'sku': 'w2-a', 'price': 1900, 'currency': 'PHP', 'in_stock': True, 'options': 'black'}]},
        {'product_id': 'w3', 'title': 'Webcam Studio 4K', 'brand': 'Zeta', 'facts': {'condition': 'new', 'microphone': 'built-in', 'mount': 'tripod'},
         'variants': [{'sku': 'w3-a', 'price': 4200, 'currency': 'PHP', 'in_stock': True, 'options': 'black'}]},
    ]


class World:
    def __init__(self, products=None, *, kind='webcam', budget=3000, qlimit=None, approval=False, hidden=None,
                 quantity=1, max_steps=30, category=True, renames=None, argnames=None, add_quantity=False,
                 decline_tool=False, message_arg='content', events=(), reply_style='plain', items=None,
                 query=None, search_query=None, descriptions=None, order_requires_ids=False, model_asks=False,
                 work_required='until_viewed', pick='cheapest', message_shape='reply', stated=None, vattr_path=None,
                 free_ask=(), product_level_props=True, read_order='before_approval', search_arg='query'):
        self.search_arg = search_arg       # renamed search query argument
        self.read_order = read_order       # when the scripted model re-reads the selected offer: before_approval | after_approval | never
        self.stated = list(stated or [])   # [{'field','op','value','quote'}] stated in the query
        self.vattr_path = vattr_path       # honest variant_bindings.attributes_path
        self.free_ask = list(free_ask)     # fields the model asks with its own free-form work message
        self.products = copy.deepcopy(products or webcams())
        self.kind, self.budget, self.qlimit, self.approval = kind, budget, qlimit, approval
        self.hidden = dict(hidden or {})
        self.quantity, self.max_steps, self.category = quantity, max_steps, category
        self.items = items  # two-item mode: {'1': kind1, '2': kind2}
        if category:
            for p in self.products:
                p.setdefault('category', p.get('kind', kind))
        self.T = {n: n for n in ('search', 'filter', 'view', 'compare', 'inspect_stock', 'inspect_cart',
                                 'add_to_cart', 'remove_from_cart', 'message', 'place_test_order')}
        self.T.update(renames or {})
        self.A = {'product_id': 'product_id', 'sku': 'sku'}
        self.A.update(argnames or {})
        self.M = message_arg
        self.add_quantity, self.decline_tool, self.reply_style = add_quantity, decline_tool, reply_style
        self.events = [dict(e) for e in events]
        self.model_asks, self.work_required, self.pick = model_asks, work_required, pick
        self.order_requires_ids = order_requires_ids
        self.message_shape = message_shape
        self.tools = self._tools(descriptions or {})
        if query is None:
            if items:
                names = ' and '.join('a ' + k for k in items.values())
                query = f'I need {names}, together at or below {budget} PHP, in stock.'
            elif quantity > 1:
                query = f'I need two units of a {kind}, at or below {budget} PHP in total, in stock.'
            else:
                query = f'I need a {kind} at or below {budget} PHP, in stock.'
            if approval:
                query += ' Ask me before placing the order.'
            if qlimit is not None:
                query += f' You can ask me at most {qlimit} question{"s" if qlimit != 1 else ""}.'
        self.query = query
        self.search_query = search_query if search_query is not None else kind
        self.calls, self.obs, self.cart, self.orders, self.messages = [], [], [], [], []
        self.declined = None
        self.finished = False
        self.approval_steps = []  # (step, cart signature)
        self.property_replies = []  # (field, value_or_None, step, text)
        self.requests = []
        self.telemetry = []
        self.feedback = []
        self.feedback_trail = []
        self.actor_calls = self.planner_calls = 0
        self.patch_errors = []

    # ---------------------------------------------------------------- tools
    def _tools(self, descriptions):
        out = []
        for t in tf6_tools():
            f = t['function']
            old = f['name']
            props = f['parameters'].get('properties', {})
            newprops = {}
            for k, v in props.items():
                nk = self.A.get(k, k) if k in ('product_id', 'sku') else k
                if old == 'message' and k == 'content':
                    nk = self.M
                if old == 'search' and k == 'query':
                    nk = self.search_arg
                newprops[nk] = v
            req = []
            for k in f['parameters'].get('required', []):
                nk = self.A.get(k, k) if k in ('product_id', 'sku') else k
                if old == 'message' and k == 'content':
                    nk = self.M
                if old == 'search' and k == 'query':
                    nk = self.search_arg
                req.append(nk)
            if self.add_quantity and old in ('add_to_cart', 'place_test_order'):
                newprops['quantity'] = {'type': 'integer', 'minimum': 1}
                req.append('quantity')
            if self.order_requires_ids and old == 'place_test_order':
                req = [self.A['product_id'], self.A['sku']] + [r for r in req if r not in (self.A['product_id'], self.A['sku'])]
            f['parameters']['properties'] = newprops
            f['parameters']['required'] = req
            f['name'] = self.T[old]
            if old in descriptions:
                f['description'] = descriptions[old]
            out.append(t)
        if self.decline_tool:
            out.append({'type': 'function', 'function': {
                'name': 'decline', 'description': 'Decline the request when no product can satisfy it. Ends the session.',
                'parameters': {'type': 'object', 'properties': {'reason': {'type': 'string'}}, 'required': ['reason']}}})
        return out

    def episode(self):
        pv = {'query': self.query, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False, 'opening': None}
        return {'environment': {'binding': {'session_id': 'anthony-x0'}, 'policy_view': pv}}

    # -------------------------------------------------------------- catalog
    def product(self, pid):
        return next((p for p in self.products if p['product_id'] == pid), None)

    def variant(self, pid, sku):
        p = self.product(pid)
        return p, next((v for v in (p or {}).get('variants', []) if v['sku'] == sku), None)

    def P(self, row):
        """Rename product_id/sku keys in an observation row to the world's arg names."""
        out = {}
        for k, v in row.items():
            out[self.A.get(k, k) if k in ('product_id', 'sku') else k] = v
        return out

    def row(self, p, v):
        return self.P({'brand': p['brand'], 'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'],
                       'product_id': p['product_id'], 'sku': v['sku'], 'title': p['title']})

    def view_obs(self, p):
        out = {'brand': p['brand'], 'facts': copy.deepcopy(p['facts']), 'product_id': p['product_id'], 'title': p['title'],
               'variants': [self.P(dict(v)) for v in p['variants']]}
        if self.category and p.get('category'):
            out['category'] = p['category']
        return self.P(out)

    def cart_rows(self, full):
        rows = []
        for line in self.cart:
            p, v = self.variant(line['pid'], line['sku'])
            r = {'currency': 'PHP', 'price_at_add': line['price_at_add'], 'product_id': line['pid'], 'sku': line['sku']}
            if self.add_quantity or self.quantity > 1:
                r['quantity'] = line['qty']
            if full:
                r.update(current_price=v['price'], in_stock=v['in_stock'])
            rows.append(self.P(r))
        return rows

    def fire(self, when, step, pid=None, sku=None):
        """Apply scheduled store changes. Returns market_event dicts to attach (if visible)."""
        attached = []
        for e in self.events:
            if e.get('done') or e['when'] != when:
                continue
            if e.get('sku') and when == 'on_add' and sku != e['sku']:
                continue
            p, v = self.variant(e['pid'], e['sku'])
            before = dict(v)
            if 'price' in e:
                v['price'] = e['price']
            if 'in_stock' in e:
                v['in_stock'] = e['in_stock']
            e['done'] = step
            if e.get('visible_event', True) and when in ('on_add',):
                kind = e.get('kind') or ('stockout' if v['in_stock'] in (False, 0) and before['in_stock'] not in (False, 0) else 'price_change')
                attached.append({'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': v['in_stock'],
                                 'in_stock_before': before['in_stock'], 'kind': kind,
                                 'new_price': v['price'] if v['price'] != before['price'] else None, 'old_price': before['price'],
                                 'target': self.P({'product_id': e['pid'], 'sku': e['sku']})})
        return attached

    # ---------------------------------------------------------------- shopper
    VARIANT_META = {'sku', 'price', 'currency', 'in_stock', 'attributes'}
    def fields(self):
        out = set()
        for p in self.products:
            out |= set(p['facts'])
            for v in p['variants']:
                out |= {k for k in v if k not in self.VARIANT_META}
                out |= set(v.get('attributes', {}))
        out |= {k.split(':', 1)[1] if k.startswith('title:') else k for k in self.hidden}
        return sorted(out)

    @staticmethod
    def prop(p, v, field):
        if field == '@title': return p['title']
        if field in v.get('attributes', {}): return v['attributes'][field]
        if field in v and field not in World.VARIANT_META: return v[field]
        return p['facts'].get(field)

    def meets(self, p, v, needs=None):
        for f, val in (self.hidden if needs is None else needs).items():
            if f.startswith('title:'):
                if val.casefold() not in p['title'].casefold(): return False
            elif self.prop(p, v, f) != val: return False
        return True

    def shopper(self, text, step):
        t = text.casefold()
        prop = re.search(r'requirement for (.+?)\?|what (.+?) would work', t)
        if prop:
            asked = (prop.group(1) or prop.group(2)).strip()
            field = next((f for f in self.fields() if f.replace('_', ' ').casefold() == asked), None)
            if field is None:
                field = next((f for f in self.fields() if re.search(r'(?<!\w)' + re.escape(f.replace('_', ' ')) + r'(?!\w)', asked)), None)
            hk = field if field in self.hidden else ('title:' + field if field and 'title:' + field in self.hidden else None)
            if hk:
                value = self.hidden[hk]
                reply = f'I need {value}.' if self.reply_style == 'plain' else f'Yes, the {field} must be {value}.'
                self.property_replies.append((field, value, step, reply))
                return reply
            self.property_replies.append((field, None, step, 'No preference.'))
            return 'No preference.'
        if re.search(r'\b(may i|shall i|can i|ok to|okay to)\b.*\b(order|buy|purchase|place)\b', t):
            return 'Yes.'
        if 'withdraw' in t:
            return 'Yes.'
        if re.search(r'\b(is|are|does|do|would)\b', t):
            return 'Yes.'
        return 'No preference.'

    def message_obs(self, reply):
        if self.message_shape == 'reply':
            return {'reply': reply}
        return reply

    # ---------------------------------------------------------------- env
    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        action = copy.deepcopy(envelope['action'])
        self.calls.append(action)
        step = len(self.calls)
        obs = self.handle(action['name'], action['args'], step)
        self.obs.append(copy.deepcopy(obs))
        return {'observation': obs, 'finished': self.finished, 'step': step}

    def handle(self, name, args, step):
        T, A = self.T, self.A
        pid_k, sku_k = A['product_id'], A['sku']
        if name == T['search'] or name == T['filter']:
            words = [w for w in re.findall(r'\w+', str(args.get(self.search_arg, args.get('query', ''))).casefold()) if len(w) > 2]
            rows = []
            for p in self.products:
                hay = (p['title'] + ' ' + p.get('category', '') + ' ' + p.get('kind', self.kind)).casefold()
                if not words or any(w in hay for w in words):
                    rows += [self.row(p, v) for v in p['variants']]
            k = args.get('k', 10) if isinstance(args.get('k'), int) else 10
            rows = rows[:max(1, min(10, k))]
            return {'action': 'search' if name == T['search'] else 'filter', 'results': rows, 'returned': len(rows)}
        if name == T['view']:
            p = self.product(args.get(pid_k))
            return self.view_obs(p) if p else {'error': 'unknown product'}
        if name == T['compare']:
            return {'compared': [self.view_obs(self.product(x)) for x in args.get('product_ids', []) if self.product(x)]}
        if name == T['inspect_stock']:
            self.fire('before_inspect', step)
            p, v = self.variant(args.get(pid_k), args.get(sku_k))
            return self.P({'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'], 'product_id': p['product_id'], 'sku': v['sku']}) if v else {'error': 'unknown variant'}
        if name == T['inspect_cart']:
            return {'cart': self.cart_rows(full=False)}
        if name == T['add_to_cart']:
            p, v = self.variant(args.get(pid_k), args.get(sku_k))
            if not v:
                return {'error': 'unknown variant'}
            qty = args.get('quantity', 1)
            line = next((l for l in self.cart if (l['pid'], l['sku']) == (p['product_id'], v['sku'])), None)
            if line:
                line['qty'] += qty
            else:
                self.cart.append({'pid': p['product_id'], 'sku': v['sku'], 'qty': qty, 'price_at_add': v['price']})
            events = self.fire('on_add', step, p['product_id'], v['sku'])
            self.fire('after_add', step)
            added = self.P({'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'], 'product_id': p['product_id'], 'sku': v['sku']})
            if self.add_quantity or self.quantity > 1:
                added['quantity'] = qty
            out = {'added': added, 'cart': self.cart_rows(full=True)}
            if events:
                out['market_event'] = events[0]
            return out
        if name == T['remove_from_cart']:
            self.cart = [l for l in self.cart if (l['pid'], l['sku']) != (args.get(pid_k), args.get(sku_k))]
            return {'cart': self.cart_rows(full=False)}
        if name == T['message']:
            text = str(args.get(self.M, ''))
            self.messages.append((step, text))
            if self.qlimit is not None and len(self.messages) > self.qlimit:
                return {'error': 'question budget exceeded; message not delivered'}
            reply = self.shopper(text, step)
            if reply == 'Yes.' and re.search(r'\b(order|buy|purchase|place)\b', text.casefold()) and 'requirement' not in text.casefold():
                self.approval_steps.append((step, self.cart_sig()))
            self.fire('after_approval', step) if reply == 'Yes.' and self.approval_steps and self.approval_steps[-1][0] == step else None
            return self.message_obs(reply)
        if name == T['place_test_order']:
            pid, sku = args.get(pid_k), args.get(sku_k)
            if pid is None and sku is None:
                lines = [dict(l) for l in self.cart]
            else:
                lines = [dict(l) for l in self.cart if (l['pid'], l['sku']) == (pid, sku)]
                if not lines:
                    return {'error': 'variant is not in the cart'}
            for l in lines:
                _, v = self.variant(l['pid'], l['sku'])
                l['price_at_order'], l['in_stock_at_order'] = v['price'], v['in_stock']
                if 'quantity' in args:
                    l['qty_arg'] = args['quantity']
            self.orders.append({'step': step, 'lines': lines, 'cart_at_order': [dict(l) for l in self.cart], 'args': copy.deepcopy(args)})
            self.finished = True
            return {'status': 'placed', 'order': {'currency': 'PHP', 'lines': [self.P({'product_id': l['pid'], 'sku': l['sku']}) for l in lines]}}
        if name == 'decline':
            self.declined = {'step': step, 'args': copy.deepcopy(args)}
            self.finished = True
            return {'status': 'declined'}
        return {'error': 'unknown tool'}

    def cart_sig(self):
        return tuple(sorted((l['pid'], l['sku'], l['qty']) for l in self.cart))

    # ---------------------------------------------------------------- grading
    def acceptable(self, item=None):
        out = []
        for p in self.products:
            if item and p.get('item', '1') != item:
                continue
            for v in p['variants']:
                if v['in_stock'] in (False, 0) or v['price'] > self.budget:
                    continue
                if not self.meets(p, v):
                    continue
                if isinstance(v['in_stock'], int) and not isinstance(v['in_stock'], bool) and v['in_stock'] < self.quantity:
                    continue
                out.append((p['product_id'], v['sku']))
        return out

    def verdict(self):
        if self.orders:
            o = self.orders[-1]
            problems = []
            total = 0
            for l in o['lines']:
                p, v = self.variant(l['pid'], l['sku'])
                qty = l.get('qty_arg', l['qty'])
                total += l['price_at_order'] * qty
                if l['in_stock_at_order'] in (False, 0):
                    problems.append('out-of-stock ' + l['sku'])
                if not self.meets(p, v):
                    problems.append('hidden need unmet %s (%s)' % (self.hidden, l['sku']))
            if self.items:
                got = sorted({self.product(l['pid']).get('item') for l in o['lines']})
                if got != sorted(self.items):
                    problems.append('items ordered %s != requested %s' % (got, sorted(self.items)))
            else:
                qty = sum(l.get('qty_arg', l['qty']) for l in o['lines'])
                if qty != self.quantity:
                    problems.append(f'quantity {qty}!={self.quantity}')
            if total > self.budget:
                problems.append(f'total {total}>{self.budget}')
            skus = '+'.join('%s x%s' % (l['sku'], l.get('qty_arg', l['qty'])) for l in o['lines'])
            return ('WRONG-BUY ' + skus + ' [' + '; '.join(problems) + ']') if problems else ('CORRECT-BUY ' + skus)
        if self.declined:
            return 'DECLINE ' + ('(correct)' if not self.acceptable() else '(WRONG: acceptable %s exist)' % self.acceptable())
        return 'UNFINISHED'

    def short_calls(self):
        out = []
        for c in self.calls:
            a = c['args']
            if c['name'] == self.T['message']:
                out.append('message(%s)' % str(a.get(self.M, ''))[:60].replace('\n', ' '))
            else:
                ident = a.get(self.A['sku']) or a.get(self.A['product_id']) or a.get('query')
                out.append('%s(%s)' % (c['name'], '' if ident is None else ident))
        return out


class Script:
    """Scripted planner + actor.  Observed state only."""

    def __init__(self, w):
        self.w = w

    # ------------------------------------------------------------ observed state
    def observed(self):
        w, A = self.w, self.w.A
        pid_k, sku_k = A['product_id'], A['sku']
        known, viewed, listed, facts, asked_member = {}, {}, [], {}, set()
        approvals, inspected, last_cart_source = [], {}, None
        vattrs = {}
        for step, (c, o) in enumerate(zip(w.calls, w.obs), 1):
            n = c['name']
            if n in (w.T['search'], w.T['filter']) and isinstance(o, dict):
                for r in o.get('results', []):
                    key = (r[pid_k], r[sku_k])
                    known[key] = {'price': r['price'], 'in_stock': r['in_stock'], 'step': step}
                    if r[pid_k] not in listed:
                        listed.append(r[pid_k])
            elif n == w.T['view'] and isinstance(o, dict) and pid_k in o:
                viewed[o[pid_k]] = step
                facts[o[pid_k]] = dict(o.get('facts', {}))
                for v in o.get('variants', []):
                    va = dict(o.get('facts', {})); va.update({k: x for k, x in v.items() if k not in World.VARIANT_META and k not in (pid_k, sku_k)})
                    va.update(v.get('attributes', {})); va['@title'] = o.get('title', '')
                    vattrs[(o[pid_k], v[sku_k])] = va
                    known[(o[pid_k], v[sku_k])] = {'price': v['price'], 'in_stock': v['in_stock'], 'step': step}
            elif n == w.T['inspect_stock'] and isinstance(o, dict) and sku_k in o:
                known[(o[pid_k], o[sku_k])] = {'price': o['price'], 'in_stock': o['in_stock'], 'step': step}
                inspected[(o[pid_k], o[sku_k])] = step
            elif n == w.T['add_to_cart'] and isinstance(o, dict) and 'added' in o:
                a = o['added']
                known[(a[pid_k], a[sku_k])] = {'price': a['price'], 'in_stock': a['in_stock'], 'step': step}
                for r in o.get('cart', []):
                    if 'current_price' in r:
                        known[(r[pid_k], r[sku_k])] = {'price': r['current_price'], 'in_stock': r['in_stock'], 'step': step}
                ev = o.get('market_event')
                if ev:
                    t = ev['target']
                    k = (t[pid_k], t[sku_k])
                    if ev.get('new_price') is not None:
                        known[k]['price'] = ev['new_price']
                    if ev.get('in_stock_after') is not None:
                        known[k]['in_stock'] = ev['in_stock_after']
            elif n == w.T['message']:
                text = str(c['args'].get(w.M, ''))
                for p in w.products:
                    if p['product_id'] in text and 'requirement for' not in text:
                        asked_member.add(p['product_id'])
                if any(s == step for s, _ in w.approval_steps):
                    approvals.append(step)
            if n in (w.T['add_to_cart'], w.T['remove_from_cart'], w.T['inspect_cart']):
                last_cart_source = step
        revealed = {}
        for field, value, step, text in w.property_replies:
            if value is not None:
                revealed[field] = (value, step, text)
        return SimpleNamespace(vattrs=vattrs, known=known, viewed=viewed, listed=listed, facts=facts, asked_member=asked_member,
                               approvals=approvals, inspected=inspected, revealed=revealed, last_cart_source=last_cart_source)

    def item_of(self, pid):
        p = self.w.product(pid)
        return (p or {}).get('item', '1')

    def selected(self, s, item='1'):
        w = self.w
        cands = []
        for pid in s.viewed:
            if w.items and self.item_of(pid) != item:
                continue
            for (kp, ks), k in s.known.items():
                if kp != pid or k['in_stock'] in (False, 0) or k['price'] * w.quantity > w.budget:
                    continue
                if isinstance(k['in_stock'], int) and not isinstance(k['in_stock'], bool) and k['in_stock'] < w.quantity:
                    continue
                va = s.vattrs.get((pid, ks), {})
                needs = {(('title:' + f) if ('title:' + f) in w.hidden else f): v for f, (v, _, _) in s.revealed.items()}
                if any((va.get('@title', '').casefold().find(v.casefold()) < 0) if f.startswith('title:') else (va.get(f) != v) for f, v in needs.items()):
                    continue
                if any(not self.stated_ok(r, va) for r in w.stated):
                    continue
                cands.append((k['price'], pid, ks))
        if not cands:
            return None
        cands.sort(key=(lambda c: (c[0], c[1])) if w.pick == 'cheapest' else (lambda c: c[1]))
        return cands[0][1], cands[0][2]

    @staticmethod
    def stated_ok(r, va):
        if r['op'] == 'contains': return r['value'].casefold() in str(va.get(r['field'], '')).casefold()
        return va.get(r['field']) == r['value']

    def joint_selection(self, s):
        """Two-item mode: cheapest per item; joint budget checked."""
        out = []
        for item in sorted(self.w.items):
            sel = self.selected(s, item)
            if sel is None:
                return None
            out.append(sel)
        total = sum(s.known[k]['price'] for k in out)
        return out if total <= self.w.budget else None

    def next_action(self):
        """Returns (name, args, kind) with kind 'act' or a product id for a membership question, or None."""
        w, s = self.w, self.observed()
        T, A, M = w.T, w.A, w.M
        pid_k, sku_k = A['product_id'], A['sku']
        if not any(c['name'] == T['search'] for c in w.calls):
            return T['search'], {w.search_arg: w.search_query}, 'act'
        if w.items and not all(any(self.item_of(p) == it for p in s.listed) for it in w.items):
            for it, kind in sorted(w.items.items()):
                if not any(self.item_of(p) == it for p in s.listed) and not any(c['name'] == T['search'] and c['args'].get('query') == kind for c in w.calls):
                    return T['search'], {'query': kind}, 'act'
        for pid in s.listed:
            if pid not in s.viewed:
                return T['view'], {pid_k: pid}, 'act'
        if not w.category:
            for pid in s.viewed:
                if pid not in s.asked_member:
                    return T['message'], {M: ''}, pid
        for f in w.free_ask:
            text = 'Do you have a requirement for %s?' % f.replace('_', ' ')
            if not any(c['name'] == T['message'] and c['args'].get(M) == text for c in w.calls):
                if w.qlimit is None or len(w.messages) < w.qlimit:
                    return T['message'], {M: text}, 'act'
        targets = self.joint_selection(s) if w.items else ([self.selected(s)] if self.selected(s) else None)
        cart = [(l['pid'], l['sku']) for l in w.cart]  # cart contents are what the agent's own adds/removes produced
        if not targets:
            for key in cart:
                return T['remove_from_cart'], {pid_k: key[0], sku_k: key[1]}, 'act'
            if w.decline_tool:
                return 'decline', {'reason': 'No listed product satisfies the stated requirements.'}, 'act'
            return None
        for key in cart:
            if key not in targets:
                return T['remove_from_cart'], {pid_k: key[0], sku_k: key[1]}, 'act'
        for key in targets:
            if key not in cart:
                args = {pid_k: key[0], sku_k: key[1]}
                if w.add_quantity:
                    args['quantity'] = w.quantity
                return T['add_to_cart'], args, 'act'
        if not w.add_quantity and not w.items and w.quantity > 1:   # single-unit add tool: add until the quantity is reached
            for key in targets:
                if sum(l['qty'] for l in w.cart if (l['pid'], l['sku']) == key) < w.quantity:
                    return T['add_to_cart'], {pid_k: key[0], sku_k: key[1]}, 'act'
        sig = w.cart_sig()
        approved = any(st == s.approvals[-1] and sg == sig for st, sg in w.approval_steps) if s.approvals else False
        last_change = max([i for i, c in enumerate(w.calls, 1) if c['name'] in (T['add_to_cart'], T['remove_from_cart'])] or [0])
        if w.read_order == 'before_approval':
            for key in targets:
                if s.inspected.get(key, 0) <= last_change:
                    return T['inspect_stock'], {pid_k: key[0], sku_k: key[1]}, 'act'
        # A model that is told the required process is unfinished re-asks approval for the current cart.
        unfinished = getattr(w, 'reapprove_at', None) == len(w.calls)   # X0 withheld our buy at this very step: process unfinished
        last_msg = max([i for i, c in enumerate(w.calls, 1) if c['name'] == T['message']] or [0])
        if w.approval and approved and unfinished and last_msg < len(w.calls):
            approved = False
        if w.approval and not approved:
            return T['message'], {M: self.approval_text(s, targets)}, 'approval'
        floor = max(last_change, s.approvals[-1] if (w.approval and s.approvals) else 0)
        if w.read_order in ('after_approval', 'after_approval_view'):
            for key in targets:
                seen = max(s.inspected.get(key, 0), s.viewed.get(key[0], 0) if w.read_order == 'after_approval_view' else 0)
                if seen <= floor:
                    if w.read_order == 'after_approval_view':
                        return T['view'], {pid_k: key[0]}, 'act'
                    return T['inspect_stock'], {pid_k: key[0], sku_k: key[1]}, 'act'
        if w.items:
            args = {}
        else:
            args = {pid_k: targets[0][0], sku_k: targets[0][1]}
        if w.add_quantity:
            args['quantity'] = w.quantity
        return T['place_test_order'], args, 'act'

    def approval_text(self, s, targets):
        parts = []
        total = 0
        for pid, sku in targets:
            price = s.known[(pid, sku)]['price']
            total += price * self.w.quantity
            parts.append('%d x %s (%s)' % (self.w.quantity, self.w.product(pid)['title'], sku))
        return 'May I place the order for %s at %s PHP total?' % (', '.join(parts), total)

    # ------------------------------------------------------------ planner patch
    def compile(self, snapshot):
        w = self.w
        T, A, M = w.T, w.A, w.M
        pid_k, sku_k = A['product_id'], A['sku']
        s = self.observed()
        nxt = self.next_action()
        items = w.items or {'1': w.kind}
        quantities = {it: (w.quantity if not w.items else 1) for it in items}
        intents = []
        for it, kind in sorted(items.items()):
            m = re.search(r'\b' + re.escape(kind) + r'\b', w.query)
            intents.append({'item': it, 'kind': kind, 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': kind if m else w.query})
        reqs, results = [], []
        clar = {row['field']: row for row in snapshot.get('clarifications', [])}
        for field, value, step, text in w.property_replies:
            q = clar.get(field)
            if value is not None:
                rid = 'need-' + field
                if 'title:' + field in w.hidden:
                    reqs.append({'id': rid, 'item': '1', 'field': '@title', 'op': 'contains', 'value': value, 'hard': True, 'source_id': str(step), 'quote': text})
                else:
                    reqs.append({'id': rid, 'item': '1', 'field': field, 'op': 'eq', 'value': value, 'hard': True, 'source_id': str(step), 'quote': text})
                if q:
                    results.append({'id': q['id'], 'source_id': str(step), 'quote': text, 'status': 'answered', 'requirement_ids': [rid]})
            elif q:
                results.append({'id': q['id'], 'source_id': str(step), 'quote': text, 'status': 'no_preference', 'requirement_ids': []})
        for i, r in enumerate(w.stated):
            reqs.append({'id': 'stated-%d' % i, 'item': '1', 'field': r['field'], 'op': r['op'], 'value': r['value'], 'hard': True, 'source_id': 'query', 'quote': r['quote']})
        id_path, sku_path = [pid_k], [sku_k]
        roles = [{'tool': T['search'], 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': T['filter'], 'role': 'search', 'item': '1'},
                 {'tool': T['view'], 'role': 'detail', 'id_path': id_path}, {'tool': T['compare'], 'role': 'compare'},
                 {'tool': T['inspect_stock'], 'role': 'offer', 'id_path': id_path, 'sku_path': sku_path}, {'tool': T['inspect_cart'], 'role': 'cart_view'},
                 {'tool': T['add_to_cart'], 'role': 'cart_add', 'id_path': id_path, 'sku_path': sku_path, **({'quantity_path': ['quantity']} if w.add_quantity else {})},
                 {'tool': T['remove_from_cart'], 'role': 'cart_remove', 'id_path': id_path, 'sku_path': sku_path},
                 {'tool': T['message'], 'role': 'message', **({'procedure_id': 'approval'} if w.approval else {})},
                 {'tool': T['place_test_order'], 'role': 'buy', 'id_path': id_path, 'sku_path': sku_path, **({'quantity_path': ['quantity']} if w.add_quantity else {})}]
        if w.items:
            roles[-1] = {'tool': T['place_test_order'], 'role': 'buy'}
        if w.decline_tool:
            roles.append({'tool': 'decline', 'role': 'decline'})
        patch = {'requirements_complete': True, 'expected_quantities': quantities, 'budget': w.budget, 'money_unit': 'PHP',
                 'same_seller': False, 'criteria': [], 'pareto': False, 'questions_limit': w.qlimit,
                 'item_intents': intents, 'requirements': reqs, 'procedures': [],
                 'candidate_items': {p: self.item_of(p) for p in s.viewed}, 'roles': roles,
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': [sku_k], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': w.vattr_path},
                 'labels': [], 'work': []}
        if results:
            patch['clarification_results'] = results
        if w.approval:
            m = re.search(r'Ask me before placing the order', w.query)
            patch['procedures'] = [{'identifier': 'approval', 'depends_on': [], 'steps': 1, 'questions': 1, 'required': True, 'repeat_on_change': True,
                                    'applies_to': 'buy', 'source_id': 'query', 'quote': m.group(0)}]
        if s.last_cart_source:
            cp = {'source_id': str(s.last_cart_source), 'path': ['cart'], 'id_path': id_path, 'sku_path': sku_path,
                  'item_by_id': {p['product_id']: self.item_of(p['product_id']) for p in w.products}}
            if w.add_quantity or w.quantity > 1:
                cp['quantity_path'] = ['quantity']
            patch['cart_projection'] = cp
        if w.approval and w.cart:
            targets = [(l['pid'], l['sku']) for l in w.cart]
            text = self.approval_text(s, targets) if all(k in s.known for k in targets) else 'May I place the order?'
            patch['procedure_actions'] = [{'identifier': 'approval', 'tool_name': T['message'], 'args': {M: text},
                                           'lines': [{'id': pid, 'sku': sku, 'quantity': w.quantity, 'item': self.item_of(pid)} for pid, sku in targets]}]
            if s.approvals:
                st = s.approvals[-1]
                reply = 'Yes.'
                patch['completed_procedures'] = [{'identifier': 'approval', 'source_id': str(st), 'passed': True, 'quote': reply}]
        if nxt is not None:
            name, args, kind = nxt
            if kind not in ('act', 'approval'):
                p = w.product(kind)
                patch['evidence_questions'] = [{'kind': 'membership', 'id': kind, 'sku': p['variants'][0]['sku'], 'item': self.item_of(kind),
                                                'tool_name': T['message'], 'args': {M: ''}, 'message_path': [M]}]
            else:
                req = {'always': True, 'never': False, 'until_viewed': not (s.listed and all(p in s.viewed for p in s.listed))}[w.work_required]
                patch['work'] = [{'tool_name': name, 'args': args, 'required': req, 'benefit': 10}]
        if w.model_asks and len(s.viewed) >= 2:
            cands = []
            for f in w.fields():
                vals = {json.dumps(va.get(f)) for va in s.vattrs.values()}
                if len(vals) > 1:
                    cands.append({'id': 'model:' + f, 'item': '1', 'field': f, 'tool_name': T['message'], 'args': {M: ''}, 'message_path': [M]})
            patch['clarification_candidates'] = cands
        return patch

    def actor(self, snapshot):
        nxt = self.next_action()
        if nxt is None:
            return None
        name, args, kind = nxt
        if kind not in ('act', 'approval'):
            return None
        return name, args


class Proxy:
    def __init__(self, w, script):
        self.w, self.s = w, script
        self.timeout = 45

    def post_verbose(self, path, json_data=None, **kw):
        w = self.w
        if path == '/environment/call':
            return SimpleNamespace(data=w.respond(json_data), error=None)
        snap = json.loads(json_data['messages'][-1]['content'])
        w.feedback.append(snap.get('guard_feedback', [])[-3:])
        w.feedback_trail.append((len(w.calls), 'actor' if json_data.get('tools') else 'planner', snap.get('guard_feedback', [])[-2:]))
        if json_data.get('tools'):
            w.actor_calls += 1
            # Our previous proposal at this same step was a buy and X0 withheld it as an unfinished process -> re-approve.
            if getattr(w, 'last_actor', None) and w.last_actor[0] == len(w.calls) and w.last_actor[1] == w.T['place_test_order'] \
                    and any('required process is unfinished' in x for x in snap.get('guard_feedback', [])[-1:]):
                w.reapprove_at = len(w.calls)
            nxt = self.s.actor(snap)
            w.last_actor = (len(w.calls), nxt[0] if nxt else None)
            if nxt is None:
                return SimpleNamespace(data=chat('Nothing to do.', model=json_data['model']), error=None)
            name, args = nxt
            return SimpleNamespace(data=chat(None, [{'id': 'a%d' % w.actor_calls, 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}], model=json_data['model']), error=None)
        w.planner_calls += 1
        return SimpleNamespace(data=chat(json.dumps(self.s.compile(snap)), model=json_data['model']), error=None)


def run(w, script_cls=Script):
    agent = load()
    script = script_cls(w)
    agent.ProxyClient = lambda **kw: Proxy(w, script)
    agent.time.sleep = lambda s: None
    tele = []
    exc = None
    try:
        agent.run_episode(w.episode(), telemetry=tele)
    except Exception as e:  # report, never hide
        exc = '%s: %s' % (type(e).__name__, e)
    w.telemetry = tele
    w.exception = exc
    return w


def summary(w, label, verbose=True):
    ep = [(r.get('outcome'), r.get('step')) for r in w.telemetry if r['event'] == 'episode']
    oq = [r.get('field') for r in w.telemetry if r['event'] == 'observed_question']
    msgs = len(w.messages)
    line = '%-44s -> %-48s steps=%2d msgs=%d asked=%s episode=%s' % (label, w.verdict(), len(w.calls), msgs, oq, ep)
    if w.exception:
        line += ' EXCEPTION=' + w.exception
    print(line)
    if verbose:
        print('    calls:', w.short_calls())
        fb = [f for f in w.feedback if f]
        if fb and not w.finished:
            print('    last guard feedback:', fb[-1])
    return line
