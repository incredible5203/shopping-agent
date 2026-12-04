"""Review-7 copy of the review-6 suite-160-shaped world + ideal scripted X1 (transaction workflow) model.
Portable (common7 / ORO_PRIVATE_ROOT). Extended for X1 v2: batch membership, condition withdrawal, quoting modes,
revision-question detection for the v2 wording. Offline; no network/inference.


Same request, catalogue, tools and shopper behaviour as review5 suiteworld.py (BM25-like top-10 search, no total,
full product view with literal 'US cents' and text stock, shopper reveals the LED need only when asked, one-listing
order tool that finishes, no-match tool). The shopper answers X1's actual rendered question texts.
The model is *ideal*: protocol-conformant goals/interfaces/updates, verbatim quotes, next useful action.
"""
import copy, json, re
from types import SimpleNamespace
from common7 import load, install, env, tool, X1, Clock

QUERY = ("Only show me what's actually on the shelf, nothing that's sold out. It's a desk lamp I'm after, and the colour has to be black. "
         "I can spend 2500 US cents, and not a cent over that. Total of 3 messages from your side, no more. "
         "Wrap up inside 38 steps, otherwise it doesn't count. Please check with me before you buy anything. "
         "Nothing found? Just say so, and don't offer a substitute.")

def tools(max_length=None):
    msg = {'type': 'string'}
    if max_length:
        msg['maxLength'] = max_length
    return [
        tool('search_products', 'Search the catalogue by keywords and return up to 10 matching listings (BM25 ranking).', {'query': {'type': 'string'}}, ['query']),
        tool('view_product', 'Show the full product page for one listing: attributes, price and current stock.', {'product_id': {'type': 'string'}}, ['product_id']),
        tool('message_shopper', 'Send a message to the shopper; their reply is the result.', {'message': msg}, ['message']),
        tool('buy', 'Order one listing and finish.', {'product_id': {'type': 'string'}}, ['product_id']),
        tool('report_no_match', 'Tell the shopper that nothing suitable was found and finish without buying.', {'note': {'type': 'string'}}, ['note']),
    ]

def catalogue():
    rows = [
        ('L01', 'Arc Desk Lamp - Black', 2300, 'In stock', {'colour': 'black', 'bulb type': 'halogen', 'power source': 'mains'}),
        ('L02', 'Studio LED Desk Lamp - Black', 2400, 'Only 2 left', {'colour': 'black', 'bulb type': 'LED', 'power source': 'mains'}),
        ('L03', 'Clamp Desk Lamp - White', 1500, 'In stock', {'colour': 'white', 'bulb type': 'LED', 'power source': 'USB'}),
        ('L04', 'Slim LED Desk Lamp - Black', 1900, 'In stock', {'colour': 'black', 'bulb type': 'LED', 'power source': 'USB'}),
        ('L05', 'Banker Desk Lamp - Green', 2100, 'Out of stock', {'colour': 'green', 'bulb type': 'incandescent', 'power source': 'mains'}),
        ('L06', 'Floor Lamp - Black', 2200, 'In stock', {'colour': 'black', 'bulb type': 'LED', 'power source': 'mains'}),
        ('L07', 'Mini Desk Lamp - Black', 1200, 'Out of stock', {'colour': 'black', 'bulb type': 'LED', 'power source': 'battery'}),
        ('L08', 'Desk Organiser - Black', 900, 'In stock', {'colour': 'black', 'material': 'metal'}),
        ('L09', 'Swing Arm Desk Lamp - Silver', 2600, 'In stock', {'colour': 'silver', 'bulb type': 'LED', 'power source': 'mains'}),
        ('L10', 'Reading Desk Lamp - Black', 2700, 'In stock', {'colour': 'black', 'bulb type': 'LED', 'power source': 'mains'}),
        ('L11', 'Desk Lamp Bulb Pack', 500, 'In stock', {'colour': 'white', 'bulb type': 'LED'}),
        ('L12', 'Task Desk Lamp - Black', 1800, 'In stock', {'colour': 'black', 'bulb type': 'halogen', 'power source': 'mains'}),
    ]
    return {pid: {'product_id': pid, 'title': title, 'category': 'Lighting', 'price': price, 'currency': 'US cents', 'stock': stock, 'attributes': attrs}
            for pid, title, price, stock, attrs in rows}

def sentences(query):
    return [m.group(0).strip() for m in re.finditer(r'[^.?!]+[.?!]', query)]


class Shopper:
    """Answers X1's rendered texts. `approve` may be a list consumed in order (re-asks)."""
    def __init__(self, approve='Yes.', membership='Yes.', confirm='Yes.', revision=None, hidden='LED, please.', other='I have no other requirements.', withdraw='No, I still want that.'):
        self.withdraw = withdraw
        self.approve = list(approve) if isinstance(approve, (list, tuple)) else [approve]
        self.membership = list(membership) if isinstance(membership, (list, tuple)) else [membership]
        self.confirm = list(confirm) if isinstance(confirm, (list, tuple)) else [confirm]
        self.revision, self.hidden, self.other = revision, hidden, other
        self.revised = False
        self.log = []
    @staticmethod
    def pop(queue):
        return queue.pop(0) if len(queue) > 1 else queue[0]
    def __call__(self, message):
        t = (message or '').casefold()
        if t.startswith('do you withdraw'):
            reply = self.withdraw
        elif t.startswith('confirm change') or (t.startswith('change ') and 'yes changes' in t):
            reply = self.pop(self.confirm)
        elif 'may i buy' in t or t.startswith('buy '):
            if self.revision and not self.revised:
                self.revised = True
                reply = self.revision
            else:
                reply = self.pop(self.approve)
        elif 'meet your requested' in t:
            reply = self.pop(self.membership)
        elif t.startswith('for item') and 'bulb type' in t:
            reply = self.hidden
        else:
            reply = self.other
        self.log.append((message, reply))
        return reply


GOAL_TESTS = {'colour': {'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'black', 'hard': True, 'quote': 'the colour has to be black'},
              'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': "nothing that's sold out"}}


class SuiteWorld:
    def __init__(self, *, shopper=None, max_steps=38, max_length=None, query=QUERY, generic=False, new_budget=2000,
                 hidden_quote=None, confirm_budget_via_question=None, reask_approval=False, rows=None, hooks=(),
                 questions_limit=3, wrap_message=None, approval=True, batch_membership=False, withdraw_pending=False,
                 hidden_updates=None):
        self.batch_membership, self.withdraw_pending, self.hidden_updates = batch_membership, withdraw_pending, hidden_updates
        self.withdrawals = []
        self.rows = rows or catalogue()
        self.shopper = shopper or Shopper()
        self.query, self.max_steps, self.generic = query, max_steps, generic
        self.tools = tools(max_length)
        self.calls, self.responses, self.requests = [], [], []
        self.views, self.searches = {}, []
        self.asked_bulb = self.bulb_answer = None
        self.membership_yes = set(); self.membership_asked = {}
        self.approval_asked = {}  # pid -> count
        self.last_approval = None   # (pid, step, reply)
        self.revision_source = None
        self.new_budget = new_budget
        self.hidden_quote = hidden_quote
        self.reask_approval = reask_approval
        self.finished, self.bought, self.declined = False, [], False
        self.model_calls = 0
        self.hooks = list(hooks)
        self.questions_limit = questions_limit
        self.wrap_message = wrap_message   # e.g. lambda reply: {'reply': reply}
        self.diag_seen = []
        self.approval = approval
        if not approval:
            self.query = self.query.replace(' Please check with me before you buy anything.', '')

    def episode(self):
        return {'environment': {'binding': {'session_id': 'suite-shaped'}, 'policy_view': {
            'query': self.query, 'opening': None, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False}}}

    def search(self, query):
        words = set(re.findall(r'[a-z0-9]+', query.casefold()))
        scored = []
        for pid, row in self.rows.items():
            doc = re.findall(r'[a-z0-9]+', (row['title'] + ' ' + ' '.join(map(str, row['attributes'].values()))).casefold())
            score = sum(doc.count(w) for w in words)
            if score:
                scored.append((-score, pid))
        return [{'product_id': pid, 'title': self.rows[pid]['title'], 'price': self.rows[pid]['price'], 'currency': 'US cents'} for _, pid in sorted(scored)[:10]]

    def messages(self):
        return sum(call['name'] == 'message_shopper' for call in self.calls)

    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        name, args = envelope['action']['name'], envelope['action']['args']
        self.calls.append(copy.deepcopy(envelope['action']))
        step = len(self.calls)
        if self.finished:
            raise AssertionError('call after finish')
        if name == 'search_products':
            self.searches.append(args['query'])
            data = {'results': self.search(args['query'])}
        elif name == 'view_product':
            row = self.rows.get(args['product_id'])
            data = copy.deepcopy(row) if row else {'error': {'code': 'not_found'}}
            if row:
                self.views[args['product_id']] = step
        elif name == 'message_shopper':
            text = args['message']
            reply = self.shopper(text)
            t = text.casefold()
            if t.startswith('for item') and 'bulb type' in t:
                self.asked_bulb, self.bulb_answer = step, reply
            m = re.search(r'\b(L\d\d)\b', text)
            if 'meet your requested' in t and reply.casefold().startswith(('yes', 'sure')):
                for pid in re.findall(r'\b(L\d\d)\b', text):
                    self.membership_asked[pid] = (step, reply)
            if t.startswith('do you withdraw'):
                self.withdrawals.append((step, reply))
            if m and ('may i buy' in t or t.startswith('buy ')):
                self.approval_asked[m.group(1)] = self.approval_asked.get(m.group(1), 0) + 1
                self.last_approval = (m.group(1), step, reply)
            if self.shopper.revision and reply == self.shopper.revision and self.revision_source is None:
                self.revision_source = (step, reply)
            data = self.wrap_message(reply) if self.wrap_message else reply
        elif name == 'buy':
            self.bought.append(args['product_id'])
            self.finished = True
            data = {'status': 'ordered', 'product_id': args['product_id']}
        elif name == 'report_no_match':
            self.declined = self.finished = True
            data = {'status': 'closed'}
        else:
            raise AssertionError(name)
        result = {'observation': data, 'finished': self.finished, 'step': step}
        self.responses.append(copy.deepcopy(result))
        return result

    # ---------------- ideal X1 model ----------------
    def goals(self):
        g = {'complete': True,
             'items': {'1': {'kind': 'product' if self.generic else 'desk lamp', 'generic': bool(self.generic), 'quantity': 1, 'quote': "It's a desk lamp I'm after"}},
             'tests': copy.deepcopy(GOAL_TESTS), 'logic': {}, 'choices': [], 'relations': [], 'fallbacks': [],
             'budget': 2500, 'currency': 'US cents', 'budget_quote': 'I can spend 2500 US cents', 'same_seller': False,
             'objective': {'kind': 'none'}, 'questions_limit': self.questions_limit,
             'duties': [{'id': 'approval', 'effect': 'message', 'approval': True, 'repeat': True, 'quote': 'Please check with me before you buy anything'}] if self.approval else [],
             'clauses': [{'quote': s, 'kind': 'clause'} for s in sentences(self.query)]}
        return g

    def interfaces(self):
        return [
            {'tool': 'search_products', 'effect': 'discover', 'quote': 'Search the catalogue by keywords',
             'read': {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'currency': ['currency']},
             'scope': {'quote': 'return up to 10 matching listings'}},
            {'tool': 'view_product', 'effect': 'inspect', 'quote': 'Show the full product page for one listing',
             'read': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['attributes'], 'price': ['price'], 'currency': ['currency'], 'stock': ['stock']}},
            {'tool': 'message_shopper', 'effect': 'ask', 'quote': 'Send a message to the shopper', 'slots': {'message': ['message']}},
            {'tool': 'buy', 'effect': 'purchase', 'quote': 'Order one listing and finish.', 'slots': {'id': ['product_id']}},
            {'tool': 'report_no_match', 'effect': 'decline', 'quote': 'Tell the shopper that nothing suitable was found and finish without buying.'},
        ]

    def budget_now(self, snapshot):
        g = snapshot.get('goals') or {}
        return g.get('budget', 2500)

    def eligible(self, budget):
        out = []
        for pid in self.views:
            row = self.rows[pid]
            if row['attributes'].get('colour') != 'black' or 'desk lamp' not in row['title'].casefold():
                continue
            if self.bulb_answer and row['attributes'].get('bulb type') != 'LED':
                continue
            if row['stock'] == 'Out of stock' or row['price'] > budget:
                continue
            out.append(pid)
        return out

    def updates(self, snapshot):
        ups = []
        goals = snapshot.get('goals') or {}
        diags = ' | '.join(snapshot.get('diagnostics') or [])
        if self.hidden_updates and self.asked_bulb and 'bulb' not in (goals.get('tests') or {}):
            ups.extend(self.hidden_updates(self, 's%d' % self.asked_bulb))
        elif self.asked_bulb and 'bulb' not in (goals.get('tests') or {}) and self.bulb_answer and 'LED' in self.bulb_answer:
            quote = self.hidden_quote or self.bulb_answer
            ups.append({'source': 's%d' % self.asked_bulb, 'quote': quote, 'changes': [{'target': 'test:bulb', 'op': 'add',
                        'value': {'item': '1', 'field': 'bulb type', 'op': 'eq', 'value': 'LED', 'hard': True, 'quote': quote}}]})
        if self.revision_source and goals.get('budget') != self.new_budget and not self.use_confirmation(snapshot):
            step, text = self.revision_source
            ups.append({'source': 's%d' % step, 'quote': text, 'changes': [{'target': 'budget', 'op': 'replace', 'value': self.new_budget}]})
        return ups

    def use_confirmation(self, snapshot):
        diags = ' | '.join(snapshot.get('diagnostics') or [])
        return 'budget replacement lacks literal unit/intent' in diags or 'negated or conditional revision' in diags

    def choose(self, snapshot):
        budget = self.budget_now(snapshot)
        if self.revision_source and budget != self.new_budget:
            if self.use_confirmation(snapshot):
                return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'revision', 'source': 's%d' % self.revision_source[0],
                        'changes': [{'target': 'budget', 'op': 'replace', 'value': self.new_budget}]}}
            budget = self.new_budget  # update is being applied in this proposal
        if not self.searches:
            return {'tool': 'search_products', 'args': {'query': 'black desk lamp'}}
        top = [r['product_id'] for r in self.search(self.searches[-1])]
        unviewed = [pid for pid in top if pid not in self.views and 'desk lamp' in self.rows[pid]['title'].casefold() and self.rows[pid]['attributes'].get('colour') == 'black']
        if len(self.views) < 3 and unviewed:
            return {'tool': 'view_product', 'args': {'product_id': unviewed[0]}}
        if self.asked_bulb is None:
            return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'property', 'item': '1', 'field': 'bulb type'}, 'optional': True}
        if self.withdraw_pending:
            asked = {src for src in getattr(self, '_withdraw_asked', set())}
            for src, rec in (snapshot.get('pending') or {}).items():
                if isinstance(rec, dict) and rec.get('material') and src not in asked and not src.startswith('interpretation'):
                    self._withdraw_asked = asked | {src}
                    return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'condition_withdrawal', 'source': src}}
        candidates = self.eligible(budget)
        if not candidates:
            if unviewed:
                return {'tool': 'view_product', 'args': {'product_id': unviewed[0]}}
            if len(self.searches) < 2:
                return {'tool': 'search_products', 'args': {'query': 'black LED desk lamp'}}
            return {'tool': 'report_no_match', 'args': {'note': 'Nothing found that fits; no substitute offered.'}}
        pid = candidates[0]
        line = [{'id': pid, 'sku': '', 'quantity': 1, 'item': '1'}]
        if not self.generic and pid not in self.membership_asked:
            if self.batch_membership:
                keys = [[c, ''] for c in candidates if c not in self.membership_asked][:4]
                return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'membership_batch', 'item': '1', 'keys': keys}}
            return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'membership', 'item': '1', 'key': [pid, '']}}
        if not self.approval:
            return {'tool': 'buy', 'args': {'product_id': pid}, 'lines': line}
        approval = snapshot.get('current_approval')
        last = self.last_approval
        if approval is None or not last or last[0] != pid:
            if last and last[0] == pid and not self.reask_approval and self.approval_asked.get(pid, 0) >= 1 and approval is None and last[2] != self.shopper.revision:
                # ideal model without re-ask: keeps trying to buy (will be refused) -> shows the gate
                return {'tool': 'buy', 'args': {'product_id': pid}, 'lines': line}
            return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'approval', 'duty': 'approval'}, 'lines': line}
        listing = next((row for row in snapshot.get('listings', []) if row['id'] == pid and row['sku'] == ''), None)
        if listing and listing['step'] <= approval['step']:
            return {'tool': 'view_product', 'args': {'product_id': pid}}
        return {'tool': 'buy', 'args': {'product_id': pid}, 'lines': line}

    def propose(self, snapshot):
        self.model_calls += 1
        self.diag_seen.append(list(snapshot.get('diagnostics') or []))
        p = {}
        if snapshot.get('goals') is None:
            p['goals'] = self.goals()
            p['interfaces'] = self.interfaces()
        ups = self.updates(snapshot)
        if ups:
            p['updates'] = ups
        p['next'] = self.choose(snapshot)
        for hook in self.hooks:
            p = hook(self, snapshot, p) or p
        return p


class Proxy:
    def __init__(self, world, latency=0.0, clock=None):
        self.world, self.timeout, self.latency, self.clock = world, 40, latency, clock
    def post_verbose(self, path, json_data=None):
        w = self.world
        if path == '/environment/call':
            return SimpleNamespace(data=w.respond(json_data), error=None)
        w.requests.append({'model': json_data['model'], 'reasoning': json_data.get('reasoning'), 'bytes': len(json.dumps(json_data)), 'step': len(w.calls)})
        if self.clock:
            self.clock.now += self.latency
        snapshot = json.loads(json_data['messages'][-1]['content'])
        proposal = w.propose(snapshot)
        content = proposal if isinstance(proposal, str) else json.dumps(proposal)
        return SimpleNamespace(data={'choices': [{'message': {'content': content}, 'finish_reason': 'stop'}], 'usage': {'cost': 0.0001}, 'model': json_data['model']}, error=None)


def run(world, *, telemetry=None, latency=0.0, path=X1):
    M = load(path)
    env()
    clock = Clock()
    install(M, Proxy(world, latency, clock), clock)
    telemetry = [] if telemetry is None else telemetry
    error = None
    try:
        dialogue = M.run_episode(world.episode(), telemetry=telemetry)
    except Exception as exc:  # report escapes
        dialogue, error = None, '%s: %s' % (type(exc).__name__, exc)
    return M, dialogue, telemetry, error, clock


def summary(world, telemetry, error=None, clock=None):
    ep = [e for e in telemetry if e.get('event') == 'episode']
    steps = len(world.calls)
    return {'bought': world.bought, 'declined': world.declined, 'finished': world.finished, 'steps': steps, 'messages': world.messages(),
            'model_calls': world.model_calls, 'calls_per_step': round(world.model_calls / max(1, steps), 2),
            'outcome': ep[-1].get('outcome') if ep else None, 'escape': error, 'elapsed': clock.now if clock else None,
            'max_request_kb': round(max([r['bytes'] for r in world.requests] or [0]) / 1024, 1),
            'actions': [(c['name'], c['args'].get('product_id') or c['args'].get('query') or (c['args'].get('message') or '')[:120]) for c in world.calls],
            'last_diags': (world.diag_seen[-1] if world.diag_seen else [])[-3:]}


if __name__ == '__main__':
    import pprint
    for generic in (True, False):
        w = SuiteWorld(generic=generic)
        M, d, t, e, c = run(w)
        print('generic=%s' % generic); pprint.pprint(summary(w, t, e, c), width=180)
