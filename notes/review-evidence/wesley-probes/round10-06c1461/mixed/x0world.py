"""Review-7 copy of the review-5/6 suite-160-shaped world + ideal scripted planner/actor for X0 (agent.py).
Portable: uses common7 (ORO_PRIVATE_ROOT). Shopper replies are configurable (hidden need, approvals, withdrawal).


The world: BM25-like top-10 keyword search with no total/continuation, a full product view
(price in literal 'US cents', stock as text), a shopper message tool answered by a scripted
shopper that reveals the hidden need only when asked, a one-listing order tool that finishes,
and a no-match tool. The planner is an *ideal* model: it emits protocol-conformant patches,
exact clause offsets, grounded quotes, and the next useful action.
"""
import copy, json, re
from types import SimpleNamespace
from common7 import load, install, env, tool, X0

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

def spans(query):
    out, start = [], 0
    for m in re.finditer(r'[^.?!]+[.?!]', query):
        s, e = m.start(), m.end()
        while query[s] == ' ':
            s += 1
        out.append((s, e))
    return out

class Shopper:
    """Hidden need: LED bulb. Mid-task budget revision on the first purchase proposal (optional).
    approve may be a list consumed in order; hidden is the reply to the bulb-type question;
    withdraw is the reply to a runtime condition-withdrawal question."""
    ACCEPT = ('yes', 'yep', 'sure', 'ok', 'okay', 'absolutely', 'sounds good', 'go ahead', 'not a problem', 'no problem', 'no need to ask')
    def __init__(self, revise_budget=True, approve='Yes, go ahead.', membership='Yes.', confirm='Yes.', hidden='LED, please.',
                 withdraw='No, I still want that.', revision_text='Actually my budget is now 2000 US cents.'):
        self.revise_budget, self.membership, self.confirm = revise_budget, membership, confirm
        self.approve = list(approve) if isinstance(approve, (list, tuple)) else [approve]
        self.hidden, self.withdraw, self.revision_text = hidden, withdraw, revision_text
        self.revised = False
        self.log = []
    def pop(self):
        return self.approve.pop(0) if len(self.approve) > 1 else self.approve[0]
    def __call__(self, message):
        text = message.casefold()
        if 'do you withdraw' in text:
            reply = self.withdraw
        elif ('itself satisfy' in text or 'itself your requested' in text) and 'may i buy' not in text and 'buy 1' not in text:
            reply = self.membership
        elif 'bulb type' in text:
            reply = self.hidden
        elif 'may i buy' in text or 'may i order' in text or 'approve' in text or 'buy 1 for' in text:
            if self.revise_budget and not self.revised:
                self.revised = True
                reply = self.revision_text
            else:
                reply = self.pop()
        elif 'change' in text or 'confirm' in text:
            reply = self.confirm
        elif 'itself your requested' in text or 'itself meet' in text:
            reply = self.membership
        else:
            reply = 'I have no other requirements.'
        self.log.append((message, reply))
        return reply

class SuiteWorld:
    def __init__(self, *, shopper=None, max_steps=38, max_length=None, query=QUERY, planner_hooks=(), rows=None):
        self.rows = rows or catalogue()
        self.shopper = shopper or Shopper()
        self.query, self.max_steps = query, max_steps
        self.tools = tools(max_length)
        self.calls, self.responses, self.requests = [], [], []
        self.views, self.searches = {}, []
        self.asked_bulb = self.bulb_answer = None
        self.proposals, self.approved, self.budget_source = [], None, None
        self.budget = 2500
        self.finished, self.bought, self.declined = False, [], False
        self.planner_hooks = list(planner_hooks)
        self.planner_calls = self.actor_calls = 0
        self.last_message_step = None

    # ---------- environment ----------
    def episode(self):
        return {'environment': {'binding': {'opaque_episode': 'suite-shaped'}, 'policy_view': {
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

    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        name, args = envelope['action']['name'], envelope['action']['args']
        self.calls.append(copy.deepcopy(envelope['action']))
        step = len(self.calls)
        if name == 'search_products':
            self.searches.append(args['query'])
            data = {'results': self.search(args['query'])}
        elif name == 'view_product':
            row = self.rows.get(args['product_id'])
            data = copy.deepcopy(row) if row else {'error': {'code': 'not_found'}}
            if row:
                self.views[args['product_id']] = step
        elif name == 'message_shopper':
            data = self.shopper(args['message'])
            self.last_message_step = step
            if 'bulb type' in args['message'].casefold() and args['message'].casefold().startswith('for the requested item'):
                self.asked_bulb, self.bulb_answer = step, data
            if data == self.shopper.revision_text and self.shopper.revise_budget:
                self.budget, self.budget_source = 2000, (step, data)
            m = re.search(r'\((L\d\d)\)', args['message'])
            low = args['message'].casefold()
            if m and ('may i buy' in low or 'buy 1 for' in low) and data.casefold().startswith(self.shopper.ACCEPT):
                self.approved = m.group(1)
        elif name == 'buy':
            self.bought.append(args['product_id'])
            self.finished = True
            data = {'status': 'ordered', 'product_id': args['product_id']}
        elif name == 'report_no_match':
            self.declined = self.finished = True
            data = {'status': 'closed'}
        else:
            raise AssertionError(name)
        result = {'observation': data, 'finished': self.finished}
        self.responses.append(copy.deepcopy(result))
        return result

    # ---------- ideal model ----------
    def messages(self):
        return sum(call['name'] == 'message_shopper' for call in self.calls)

    def eligible(self):
        out = []
        for pid in self.views:
            row = self.rows[pid]
            if row['attributes'].get('colour') != 'black' or 'desk lamp' not in row['title'].casefold():
                continue
            if self.bulb_answer and 'LED' in self.bulb_answer and row['attributes'].get('bulb type') != 'LED':
                continue
            if row['stock'] == 'Out of stock' or row['price'] > self.budget:
                continue
            out.append(pid)
        return out

    def choose(self):
        """Next useful action for both planner work and actor calls."""
        if not self.searches:
            return 'search_products', {'query': 'black desk lamp'}
        top = [r['product_id'] for r in self.search(self.searches[-1])]
        unviewed = [pid for pid in top if pid not in self.views and 'desk lamp' in self.rows[pid]['title'].casefold() and self.rows[pid]['attributes'].get('colour') == 'black']
        if len(self.views) < 3 and unviewed:
            return 'view_product', {'product_id': unviewed[0]}
        if self.asked_bulb is None:
            return None, None   # runtime-authored clarification question
        candidates = self.eligible()
        if not candidates:
            if unviewed:
                return 'view_product', {'product_id': unviewed[0]}
            if len(self.searches) < 2:
                return 'search_products', {'query': 'black LED desk lamp'}
            return 'report_no_match', {'note': 'Nothing found that fits; no substitute offered.'}
        pid = candidates[0]
        if self.approved != pid:
            return None, None   # runtime-authored combined membership+approval question
        if self.views[pid] <= self.last_message_step:
            return 'view_product', {'product_id': pid}
        return 'buy', {'product_id': pid}

    def compile(self, snapshot):
        q = self.query
        clauses = []
        for s, e in spans(q):
            text = q[s:e]
            low = text.casefold()
            if 'desk lamp' in low and 'colour' in low:
                kind, targets = 'hard', ['colour-black', '1']
            elif 'shelf' in low:
                kind, targets = 'hard', ['1']
            elif 'us cents' in low:
                kind, targets = 'hard', ['budget', 'money_unit']
            elif 'messages' in low:
                kind, targets = 'procedure', ['questions_limit']
            elif 'check with me' in low:
                kind, targets = 'procedure', ['approval']
            elif 'nothing found' in low or 'just say so' in low:
                kind, targets = 'procedure', ['1']
            else:
                kind, targets = 'context', []
            clauses.append({'span': [s, e], 'quote': text, 'kind': kind, 'item': '1', 'targets': targets})
        reqs = [{'id': 'colour-black', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'black', 'hard': True, 'source_id': 'query', 'quote': 'the colour has to be black'}]
        patch = {
            'requirements_complete': True,
            'item_intents': [{'item': '1', 'kind': 'desk lamp', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': "It's a desk lamp I'm after"}],
            'requirements': reqs,
            'expected_quantities': {'1': 1}, 'budget': 2500, 'money_unit': 'US cents', 'same_seller': False,
            'criteria': [], 'pareto': False, 'questions_limit': 3,
            'procedures': [{'identifier': 'approval', 'depends_on': [], 'steps': 1, 'questions': 1, 'required': True, 'repeat_on_change': True,
                            'applies_to': 'buy', 'source_id': 'query', 'quote': 'Please check with me before you buy anything'}],
            'roles': [{'tool': 'search_products', 'role': 'search'}, {'tool': 'view_product', 'role': 'detail', 'id_path': ['product_id']},
                      {'tool': 'message_shopper', 'role': 'message'}, {'tool': 'buy', 'role': 'buy', 'id_path': ['product_id']},
                      {'tool': 'report_no_match', 'role': 'decline'}],
            'record_bindings': {'price_path': ['price'], 'currency_path': ['currency'], 'stock_path': ['stock']},
            'candidate_items': {pid: '1' for pid in self.views},
            'labels': [], 'work': [],
        }
        if not self.calls:
            patch['clauses'] = clauses
        if self.views and self.asked_bulb is None:
            patch['clarification_candidates'] = [{'id': 'bulb', 'item': '1', 'field': 'bulb type', 'tool_name': 'message_shopper', 'args': {'message': ''}, 'message_path': ['message']}]
        if self.bulb_answer and 'LED' not in self.bulb_answer:
            src = str(self.asked_bulb)
            patch['clarification_results'] = [{'id': 'bulb', 'source_id': src, 'quote': self.bulb_answer, 'status': 'no_preference', 'requirement_ids': []}]
        elif self.bulb_answer:
            src = str(self.asked_bulb)
            patch['requirements'] = reqs + [{'id': 'bulb-led', 'item': '1', 'field': 'bulb type', 'op': 'eq', 'value': 'LED', 'hard': True, 'source_id': src, 'quote': self.bulb_answer}]
            patch['clarification_results'] = [{'id': 'bulb', 'source_id': src, 'quote': self.bulb_answer, 'status': 'answered', 'requirement_ids': ['bulb-led']}]
        if self.budget_source:
            patch['budget'] = 2000
            patch['rule_updates'] = [{'field': 'budget', 'source_id': str(self.budget_source[0]), 'quote': self.budget_source[1]}]
        name, args = self.choose()
        if name is None and self.asked_bulb is not None:
            pid = self.eligible()[0]
            patch['evidence_questions'] = [{'kind': 'membership_approval', 'id': pid, 'sku': '', 'item': '1', 'procedure_id': 'approval',
                                            'tool_name': 'message_shopper', 'args': {'message': ''}, 'message_path': ['message']}]
        elif name:
            patch['work'] = [{'kind': 'verify' if name == 'view_product' else 'retrieve', 'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        for hook in self.planner_hooks:
            patch = hook(self, patch) or patch
        return patch

class Proxy:
    def __init__(self, world):
        self.world, self.timeout = world, 45
    def post_verbose(self, path, json_data=None):
        w = self.world
        if path == '/environment/call':
            return SimpleNamespace(data=w.respond(json_data), error=None)
        w.requests.append({'model': json_data['model'], 'kind': 'actor' if json_data.get('tools') else 'planner', 'step': len(w.calls)})
        if json_data.get('tools'):
            w.actor_calls += 1
            name, args = w.choose()
            if name is None:
                name, args = 'search_products', {'query': 'black desk lamp'}
            message = {'content': None, 'tool_calls': [{'id': 'a', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}]}
        else:
            w.planner_calls += 1
            message = {'content': json.dumps(w.compile(json.loads(json_data['messages'][-1]['content'])))}
        return SimpleNamespace(data={'choices': [{'message': message, 'finish_reason': 'stop'}], 'usage': {'cost': 0.0001}, 'model': json_data['model']}, error=None)

def run(world, *, telemetry=None, path=X0):
    B = load(path)
    env()
    install(B, Proxy(world))
    telemetry = [] if telemetry is None else telemetry
    dialogue = B.run_episode(world.episode(), telemetry=telemetry)
    return B, dialogue, telemetry

def summary(world, telemetry):
    ep = [e for e in telemetry if e.get('event') == 'episode']
    return {'steps': len(world.calls), 'messages': world.messages(), 'planner_calls': world.planner_calls, 'actor_calls': world.actor_calls,
            'planner_per_step': round(world.planner_calls / max(1, len(world.calls)), 2), 'bought': world.bought, 'declined': world.declined,
            'finished': world.finished, 'outcome': ep[-1].get('outcome') if ep else None,
            'actions': [(c['name'], c['args'].get('product_id') or c['args'].get('query') or (c['args'].get('message') or '')[:110]) for c in world.calls]}
