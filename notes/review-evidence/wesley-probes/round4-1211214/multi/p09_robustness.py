"""P9/P10: robustness — refusal loops, small max_steps, failed terminal call, message-tool wording,
compile strictness, malformed model output, detail error, before_cart approval deadlock, cart without quantity."""
import copy
from harness import *

ITEM = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPROVAL = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask for my approval before buying',
            'action': {'tool': 'message', 'args': {'content': 'May I buy this?'}}, 'repeat_on_change': True, 'depends_on': []}
Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
P3 = [product('a', 'Widget A', 30), product('b', 'Widget B', 40), product('c', 'Widget C', 50), product('d', 'Widget D', 60)]

# 9.1 'No, do not buy it.' with no question limit
w = World(P3, Q, shopper=lambda t, w: 'No, do not buy it.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]))
show('P9.1 approval refused, no question limit', r)

# 9.2 unresolved approval reply (clarifying question back) -> single shot?
w = World(P3, Q, shopper=lambda t, w: 'Which widget is that, and what does it cost?')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]))
show('P9.2 approval reply is a counter-question', r)

# 9.3 small max_steps
for steps in (6, 7, 8, 9, 12):
    for with_approval in (False, True):
        q = Q if with_approval else 'Buy one widget within 100 credits.'
        w = World(P3, q, max_steps=steps)
        r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL] if with_approval else []))
        show(f'P9.3 max_steps={steps} approval={with_approval}', r)

# 9.4 purchase call returns an error observation (e.g. world needs cart first / transient) -> no recovery?
w = World(P3, 'Buy one widget within 100 credits.')
state = {'n': 0}
def buy_error(world, name, args):
    if name == 'buy' and state['n'] == 0:
        state['n'] += 1
        return {'error': 'order failed: price changed, please retry'}
    return None
w.on_call = buy_error
r = run(w, contract(items=[ITEM], budget=BUDGET))
show('P9.4 first buy returns error observation (finished=false)', r)

# 9.5 message tool wording without send/ask/tell/contact/reply before "shopper"
for desc in ['Message the shopper; the reply is the result.', 'Chat with the shopper.', 'Talk to the customer and get their answer.']:
    tools = plain_tools(message_desc=desc)
    w = World(P3, Q, tools=tools)
    r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]))
    show(f'P9.5 approval world, message tool description={desc!r}', r)
    w = World([product('a', 'Widget A', 30, size='M'), product('b', 'Widget B', 40, size='L')], 'Buy one widget within 100 credits.', tools=tools)
    r = run(w, contract(items=[ITEM], budget=BUDGET))
    show(f'P9.5b no approval (hidden-need question path), message description={desc!r}', r)

# 9.6 compile strictness: model flags one soft nuance as unresolved / slightly misquotes
c = contract(items=[ITEM], budget=BUDGET)
c['complete'] = False; c['unresolved'] = ['"ideally lightweight" is a soft preference']
w = World(P3, 'Buy one widget within 100 credits, ideally lightweight.')
r = run(w, c)
show('P9.6a compile: complete=false for a soft preference', r)
c = contract(items=[ITEM], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
w = World(P3, 'Buy one widget within 100  credits.')  # double space in request
r = run(w, c)
show('P9.6b compile: budget quote differs only by whitespace from request', r)
c = contract(items=[{'key': '1', 'kind': 'Widget', 'quote': 'widget', 'quantity': 1, 'generic': False}], budget=BUDGET)
w = World(P3, 'Buy one widget within 100 credits.')
r = run(w, c)
show('P9.6c compile: kind capitalised differently from quote', r)

# 9.7 malformed-but-plausible interpret output: reply as a bare string
def bad_interpret(question, kind, reply):
    return {'reply': 'yes', 'revisions': [], 'unresolved': []}
w = World(P3, Q, shopper=lambda t, w: 'Sure thing, buy it.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=bad_interpret)
show('P9.7 interpret returns {"reply":"yes"} (string, not object)', r)
def none_interpret(question, kind, reply):
    return {'reply': {'answer': 'yes', 'quote': reply['reply'] if isinstance(reply, dict) else reply}, 'revisions': None}
w = World(P3, Q, shopper=lambda t, w: 'Sure thing, buy it.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=none_interpret)
show('P9.7b interpret returns revisions:null', r)

# 9.8 a single view returns an error (stale id) -> global store reset?
P5 = P3 + [product('e', 'Widget E', 20)]
w = World(P5, 'Buy one widget within 100 credits.')
def view_err(world, name, args):
    if name == 'view' and args.get('product_id') == 'a':
        return {'error': 'product temporarily unavailable'}
    return None
w.on_call = view_err
r = run(w, contract(items=[ITEM], budget=BUDGET))
show('P9.8 view(a) returns an error observation', r)
