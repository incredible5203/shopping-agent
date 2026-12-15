"""A fixture store that can refuse: v21 instrument I9.

Why. checks/end_path_cases.py (v20) ran against checks/finish.py's store, which accepts every cart write and refuses
a checkout only by a fixed count. So the fixtures could test only the outcomes the plan intended, and none of the
failures Kevin's Codex review found: a refused write in a repair, a budget broken by a repair, a refusal or a
question repeated at the approval step. The root cause: the fixture's store could not refuse, and the fixtures read
neither the final order nor the message count.

What it adds to checks/finish.py's store (whose listings, tools and episode set-up it reuses unchanged):
  - refused cart writes: `refuse_writes`, a list of (item_id, rule); rule 'add' refuses a write that sets a line
    above 0, 'any' every write to the line, an int n only the n-th write to the line (1-based);
  - a checkout ceiling: `ceiling`, a total above which every checkout is refused (a store limit below the local cap);
  - checkout events, as races 51-54 show them: `events`, a list applied one per checkout, in order, each refusing that
    checkout: ('stock', item) the line sells out; ('budget', amount) the shopper's budget falls to amount (it becomes
    the ceiling); ('price', item, price) the listing's price rises; ('drop', text) a requirement is dropped (the reply
    carries the text, nothing else changes); `refusal_shape='race'` answers an event's refusal as races 51-54 do (the
    store's success flag beside a `refusal` list) instead of the plain {'status': 'refused', 'reason': ...};
    `budget_holds=False` makes a budget event speak only, so a later checkout above the new limit is accepted, as the
    races accept a second checkout (R3); the order is then judged against the limit by the fixture;
  - shopper replies: `replies`, given in order to message_customer; DELIVERY_FAIL gives the error a failed message
    gets; the messages sent are counted;
  - a model: `model(kind_text) -> reply text or None`, None giving a 503, so each fixture scripts the light and heavy
    replies it needs.
Every call is recorded in Codex's form ('p-c00001=0', 'p-c00009=1 refused', 'checkout 900', 'checkout 1500 refused',
'message ...'), with the outcome and the key trace entries, so a fixture can expect the final order, the message count
and the trace.

--self-test rebuilds Codex's twelve end-path cases (notes/review-fork2-v20-codex-2026-12-15/scripts/finish-Codex.py)
on this store and compares outcome, purchase and store calls with Codex's recorded output for v19 and v20.

usage: python3 -I -B fixture_store.py --self-test        (from any directory)
"""
import json
import os
import runpy
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FORK = os.path.realpath(os.path.join(HERE, '..', '..'))
LIB = runpy.run_path(os.path.join(FORK, 'checks', 'finish.py'), run_name='lib')
DELIVERY_FAIL = {'error': 'Message delivery failed.'}
EVENT_TEXT = {
    'stock': 'Just so you know, the last of those has been bought, and the page is showing zero left.',
    'budget': "Money's tighter now, so the new limit is {amount} in total.",
    'price': 'Your suggestion has gone up since you named it.',
    'drop': '{text}',
}
TRACE_KINDS = ('end_counts_fixed', 'count_fix', 'cart_refused', 'end_faults', 'proven_order_refused', 'proven_order',
               'proven_order_no_room', 'proven_order_held', 'proven_order_unmatched', 'forced_buy', 'forced_buy_held',
               'cart_rebuilt', 'rebuilt_buy', 'forced_refuse', 'refusal_stands', 'gate', 'gate_unproven',
               'gate_code_asks', 'code_gate', 'starved', 'swap_refused', 'loop_guess', 'history_cut')


class Store:
    def __init__(self, listings, ceiling=None, refuse_writes=(), events=(), replies=(), refusal_shape='plain', budget_holds=True):
        self.listings = {l['item_id']: dict(l) for l in listings}
        self.cart, self.step, self.ended = {}, 0, None
        self.ceiling = ceiling
        self.refuse_writes = list(refuse_writes)
        self.events = list(events)
        self.replies = list(replies)
        self.writes = {}
        self.calls, self.messages = [], []
        self.armed = False   # refusals and events apply only once the episode is set up (episode() arms the store)
        self.refusal_shape = refusal_shape   # 'plain' {'status': 'refused', ...}; 'race': the races' success flag + refusal list
        self.budget_holds = budget_holds     # False: a budget event only speaks, and a later checkout is accepted (races 51-54)

    def cart_state(self):
        lines = [{'item_id': i, 'quantity': n, 'price': self.listings[i]['price']} for i, n in self.cart.items() if n > 0]
        return {'lines': lines, 'total': sum(l['price'] * l['quantity'] for l in lines)}

    def refused_write(self, item, qty):
        if not self.armed:
            return False
        n = self.writes[item] = self.writes.get(item, 0) + 1
        for line, rule in self.refuse_writes:
            if line == item and (rule == 'any' or (rule == 'add' and qty > 0) or (isinstance(rule, int) and rule == n)):
                return True
        return False

    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.step += 1
        done = False
        if name == 'cart_set':
            item, qty = args['item_id'], int(args.get('quantity', 1))
            if self.refused_write(item, qty) or (qty > 0 and not self.listings.get(item, {}).get('in_stock', True)):
                self.calls.append(f'{item}={qty} refused')
                seen = {'error': 'quantity unavailable'}
            else:
                self.calls.append(f'{item}={qty}')
                self.cart[item] = qty
                seen = self.cart_state()
        elif name == 'cart_show':
            self.calls.append('cart_show')
            seen = self.cart_state()
        elif name == 'open_item':
            self.calls.append('open_item')
            seen = self.listings.get(args.get('item_id'), {'error': 'no such item'})
        elif name == 'checkout':
            total = self.cart_state()['total']
            if self.events and self.armed:
                event = self.events.pop(0)
                kind = event[0]
                if kind == 'stock':
                    self.listings[event[1]]['in_stock'] = False
                elif kind == 'budget' and self.budget_holds:
                    self.ceiling = event[1]
                elif kind == 'price':
                    self.listings[event[1]]['price'] = event[2]
                text = EVENT_TEXT[kind].format(amount=event[1] if kind == 'budget' else '', text=event[1] if kind == 'drop' else '')
                self.calls.append(f'checkout {total} refused ({kind})')
                seen = ({'observation': {'status': 'ordered'}, 'refusal': [text]} if self.refusal_shape == 'race'
                        else {'status': 'refused', 'reason': text})
            elif self.armed and self.ceiling is not None and total > self.ceiling:
                self.calls.append(f'checkout {total} refused')
                seen = {'status': 'refused', 'reason': 'The order total is over what I can spend.'}
            else:
                self.calls.append(f'checkout {total}')
                seen, done, self.ended = {'status': 'ordered', 'order': self.cart_state()}, True, ('bought', dict(self.cart))
        elif name == 'end_without_buying':
            self.calls.append('end_without_buying')
            seen, done, self.ended = {'status': 'ended'}, True, ('declined', {})
        elif name == 'message_customer':
            text = str(args.get('text') or '')
            self.messages.append(text)
            self.calls.append('message ' + text[:60])
            reply = self.replies.pop(0) if self.replies else {'reply': 'Thanks.'}
            seen = reply if isinstance(reply, dict) else {'reply': reply}
        else:
            self.calls.append(str(name))
            seen = {'results': []}
        return {'observation': seen, 'finished': done, 'step': self.step}


def load(path):
    return LIB['load'](path)


def install(client, store, model=None):
    """Store calls go to the store; a model call gets model(prompt text) -> reply text, or a 503 when it gives None."""
    def post(self, route, body):
        if route == '/environment/call':
            return LIB['Reply'](store.respond(body))
        text = model(json.dumps(body)) if model else None
        if text is None:
            return LIB['Reply'](None, {'status': 503, 'body': 'no model in offline cases'})
        return LIB['Reply']({'choices': [{'message': {'role': 'assistant', 'content': text}, 'finish_reason': 'stop'}],
                             'usage': {'prompt_tokens': 1200, 'completion_tokens': 80, 'cost': 0.0004}})
    client.post_verbose = post


def episode(m, client, store, items, budget=None, scope='total', pick='any', steps=40, cart=(), model=None):
    """checks/finish.py's episode set-up, on this store."""
    install(client, store, model)
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': steps}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing in the store fits the request.'},
                'pick': pick, 'budget_scope': scope if budget is not None else None, 'process': []}
    ep.budget = budget
    ep.items = [m.Item(name, shelf, qty, list(musts)) for name, shelf, qty, musts in items]
    ep.price_key, ep.stock_key = 'price', 'in_stock'
    listings = list(store.listings.values())
    ep.absorb({'results': [{k: v for k, v in l.items() if k != 'attributes'} for l in listings]})
    for l in listings:
        ep.absorb(l)
    if cart:
        ep.set_cart(dict(cart), 0)
    store.calls.clear()
    store.writes.clear()
    store.armed = True
    return ep


def force_end(ep, m, request):
    """End the episode as the spend guard ends it (Codex's way): the loop starves at once, then end_episode runs."""
    ep.request = request
    ep.no_credit = False
    ep.in_rate[m.LIGHT] = 1e-3
    ep.cost = ep.limits.spend_hard - 0.006
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': request}]
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    assert ep.starved, 'the loop did not starve'
    ep.end_episode()


def outcome(ep, store, kinds=TRACE_KINDS):
    state, bought = store.ended or ('unfinished', {})
    return {'outcome': state, 'bought': {i: q for i, q in bought.items() if q > 0}, 'calls': list(store.calls),
            'messages': len(store.messages), 'events': [e['kind'] for e in ep.trace if e.get('kind') in kinds]}


# --- the self-test: Codex's twelve end-path cases, rebuilt on this store -------------------------------------------
BLUE, CHEAP, HOOD = 'p-c00001', 'p-c00009', 'p-h00002'


def codex_case(m, client, qty=1, held=1, cap=2000, scope='total', limit=None, hood=False, block=None, left=35,
               alternative=True, direct=False):
    listings = LIB['CARDS'] + ([LIB['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})] if alternative else []) \
        + [LIB['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
    if not alternative:
        listings = LIB['CARDS'] + [LIB['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
    store = Store(listings, ceiling=limit, refuse_writes=[(block, 'add')] if block else [])
    items = LIB['TWO'] if hood else [('cardigan', 'Cardigans', qty, ['color: blue'])]
    cart = [(BLUE, held)] + ([(HOOD, 1)] if hood else [])
    ep = episode(m, client, store, items, budget=cap, scope=scope, cart=cart, steps=len(cart) + left)
    request = (f'Buy {qty} blue cardigan(s)' + (' and one black hoodie' if hood else '')
               + f' for at most {cap} ' + ('in total.' if scope == 'total' else 'each.'))
    if direct:
        ep.request = request
        ep.no_credit = False
        ep.in_rate[m.LIGHT] = 1e-3
        ep.cost = ep.limits.spend_hard - 0.006
        ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': request}]
        ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
        ep.order_proven('finish')
    else:
        force_end(ep, m, request)
    return outcome(ep, store)


CODEX_CASES = [
    ('joint repair control', dict(hood=True, limit=2000)),
    ('replacement accepted, 3 steps', dict(hood=True, limit=2000, left=3)),
    ('replacement refused, 3 steps', dict(hood=True, limit=2000, block=CHEAP, left=3)),
    ('2 units at 1200 each', dict(qty=2, held=2, cap=1200, scope='each', limit=2400)),
    ('2 units at 2400 total', dict(qty=2, held=2, cap=2400, limit=2400)),
    ('store limit below local cap', dict(limit=1200)),
    ('quantity edit refused', dict(qty=2, cap=3500, block=BLUE)),
    ('quantity repair, 2 steps', dict(qty=2, cap=3500, left=2)),
    ('quantity repair, 3 steps', dict(qty=2, cap=3500, left=3)),
    ('quantity repair, 4 steps', dict(qty=2, cap=3500, left=4)),
    ('direct order_proven control, 2 steps', dict(qty=2, cap=3500, left=2, direct=True)),
    ('quantity increase above total cap, no alternative', dict(qty=2, alternative=False)),
]


def store_test():
    """The store's own rules, without an agent."""
    L = LIB['listing']
    def call(store, name, **args):
        return store.respond({'action': {'name': name, 'args': args}})['observation']
    checks = []
    st = Store([L(BLUE, 'Cardigans', 1500, {}), L(CHEAP, 'Cardigans', 1000, {})],
               events=[('stock', BLUE), ('budget', 1200), ('price', CHEAP, 1300), ('drop', 'Colour no longer matters.')],
               replies=['Yes, go ahead.', DELIVERY_FAIL], refuse_writes=[(CHEAP, 2)])
    st.armed = True
    call(st, 'cart_set', item_id=BLUE, quantity=1)
    checks.append(('a stock event refuses and sells the line out', call(st, 'checkout').get('status') == 'refused' and st.listings[BLUE]['in_stock'] is False))
    checks.append(('a sold-out line cannot be added again', 'error' in call(st, 'cart_set', item_id=BLUE, quantity=1)))
    call(st, 'cart_set', item_id=BLUE, quantity=0)
    call(st, 'cart_set', item_id=CHEAP, quantity=1)
    checks.append(('a budget event refuses and sets the ceiling', call(st, 'checkout').get('status') == 'refused' and st.ceiling == 1200))
    checks.append(('a price event refuses and raises the price', call(st, 'checkout').get('status') == 'refused' and st.listings[CHEAP]['price'] == 1300))
    checks.append(('a drop event refuses with its text', call(st, 'checkout').get('reason') == 'Colour no longer matters.'))
    checks.append(('then the ceiling refuses 1300 > 1200', call(st, 'checkout').get('status') == 'refused'))
    checks.append(('the n-th write rule refuses the 2nd write only', 'error' in call(st, 'cart_set', item_id=CHEAP, quantity=0) and 'error' not in call(st, 'cart_set', item_id=CHEAP, quantity=0)))
    checks.append(('replies in order', call(st, 'message_customer', text='May I?') == {'reply': 'Yes, go ahead.'}))
    checks.append(('a failed delivery', call(st, 'message_customer', text='May I?') == DELIVERY_FAIL and len(st.messages) == 2))
    st2 = Store([L(BLUE, 'Cardigans', 1500, {})], ceiling=1000, refuse_writes=[(BLUE, 'any')])
    checks.append(('nothing is refused before the store is armed', 'error' not in call(st2, 'cart_set', item_id=BLUE, quantity=1) and call(st2, 'checkout').get('status') == 'ordered'))
    for name, ok in checks:
        print('ok ' if ok else 'BAD', 'store:', name)
    return sum(ok for _, ok in checks), len(checks)


def self_test():
    sgood, stotal = store_test()
    recorded = {}
    path = os.path.join(FORK, '..', '..', 'notes', 'review-fork2-v20-codex-2026-12-15', 'out', 'finish.jsonl')
    for line in open(path):
        row = json.loads(line)
        recorded[row['case']] = row
    good = total = 0
    for version in (19, 20):
        m, client = load(os.path.join(FORK, f'agent_v{version}.py'))
        for name, kw in CODEX_CASES:
            got = codex_case(m, client, **kw)
            want = recorded[name][f'v{version}']
            # Codex labels a checkout by its total whatever the store answered; refused cart writes are marked alike
            calls = [c.split(' refused')[0] if c.startswith('checkout ') else c for c in got['calls']]
            same = (got['outcome'], got['bought'], calls) == (want['outcome'], want['bought'], want['calls'])
            total += 1
            good += same
            print('ok ' if same else 'BAD', f'v{version}', name, '|', got['outcome'], got['bought'], got['calls'],
                  '' if same else f"| Codex: {want['outcome']} {want['bought']} {want['calls']}")
    print(f'store rules: {sgood} of {stotal}')
    print(f'equal to Codex\'s recorded outcome, purchase and calls: {good} of {total}')
    sys.exit(0 if good == total and sgood == stotal else 1)


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    print(__doc__)
