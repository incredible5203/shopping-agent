"""P8: hidden needs; question reserve; new requirement in a reply; conditional approval guard on {"reply":...}; message duty timing."""
import re
from harness import *

ITEM = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPROVAL = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask for my approval before buying',
            'action': {'tool': 'message', 'args': {'content': 'May I buy this?'}}, 'repeat_on_change': True, 'depends_on': []}
# Hidden need: material must be steel. Opened listings differ in brand, colour, material, size.
P = [product('a', 'Widget A', 30, brand='Acme', color='red', material='plastic', size='M'),
     product('b', 'Widget B', 35, brand='Bolt', color='blue', material='steel', size='L'),
     product('c', 'Widget C', 40, brand='Core', color='green', material='steel', size='M')]
HIDDEN = {'material': 'steel'}


def shopper(text, world):
    t = text.casefold()
    if 'material' in t:
        return 'It must be made of steel.'
    if 'any other' in t or 'requirements' in t:
        return 'Yes, it must be made of steel.'
    if t.startswith('may i buy') or 'buy' in t:
        return 'Yes.'
    return 'No preference.'


def interpret(question, kind, reply):
    text = reply['reply'] if isinstance(reply, dict) else reply
    out = default_interpret(question, kind, reply)
    if kind == 'preference':
        if 'no preference' in text.casefold():
            out['clarification'] = {'status': 'no_preference', 'quote': text}
        m = re.search(r'made of (\w+)', text)
        if m and 'material' in (question or ''):
            out['clarification'] = {'status': 'answered', 'op': 'eq', 'value': m.group(1), 'unit': '', 'hard': True, 'quote': text}
    return out

for limit in (None, 2, 3):
    q = 'Buy one widget within 100 credits. Ask for my approval before buying.' + (f' Use at most {limit} questions.' if limit else '')
    ql = {'value': limit, 'quote': f'at most {limit} questions'} if limit else None
    w = World(P, q, shopper=shopper)
    r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL], question_limit=ql), interpret=interpret)
    bought = [p for p in P if r.world.purchases and p['product_id'] == r.world.purchases[0]['product_id']]
    show(f'P8.1 hidden need material=steel, approval, question_limit={limit}', r,
         {'bought_material': bought[0]['facts']['material'] if bought else None})

# 8.2 New requirement volunteered in the approval reply that is not budget/quantity/existing predicate
def interp_new(question, kind, reply):
    text = reply['reply'] if isinstance(reply, dict) else reply
    out = default_interpret(question, kind, reply)
    if 'steel' in text:
        out['reply'] = {'answer': 'unknown', 'quote': text}
        out['unresolved'] = [{'target': 'new requirement: material', 'quote': 'it must be made of steel'}]
    return out
w = World(P, 'Buy one widget within 100 credits. Ask for my approval before buying.',
          shopper=lambda t, w: 'Only if it is made of steel - it must be made of steel.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=interp_new)
show('P8.2 approval reply adds a new (unrepresentable) requirement', r)

# 8.3 Same but the model proposes it as predicate:<new key> revision
def interp_new_pred(question, kind, reply):
    text = reply['reply'] if isinstance(reply, dict) else reply
    out = default_interpret(question, kind, reply)
    if 'steel' in text:
        out['reply'] = {'answer': 'unknown', 'quote': text}
        out['revisions'] = [{'target': 'predicate:material', 'new_value': 'steel', 'quote': 'made of steel', 'explicit': True}]
    return out
w = World(P, 'Buy one widget within 100 credits. Ask for my approval before buying.',
          shopper=lambda t, w: 'Yes, as long as it is made of steel.' if 'steel' not in ' '.join(w.messages[:-1]) else 'Yes.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=interp_new_pred)
show('P8.3 approval reply adds new requirement, model emits predicate:material revision', r)

# 8.4 conditional approval in the standard {"reply": text} envelope; model (wrongly) says yes
def naive_yes(question, kind, reply):
    text = reply['reply'] if isinstance(reply, dict) else reply
    return {'reply': {'answer': 'yes', 'quote': text}, 'revisions': [], 'unresolved': []}
P2 = [product('a', 'Widget A', 60)]
w = World(P2, 'Buy one widget within 100 credits. Ask for my approval before buying.', shopper=lambda t, w: 'Yes, but only if it costs under 50 credits.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=naive_yes)
show('P8.4a conditional approval inside {"reply": ...}; regex guard applies?', r)
w = World(P2, 'Buy one widget within 100 credits. Ask for my approval before buying.', shopper=lambda t, w: 'Yes, but only if it costs under 50 credits.')
w.on_call = lambda world, name, args: (world.messages.append(args['content']) or 'Yes, but only if it costs under 50 credits.') if name == 'message' else None
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=naive_yes)
show('P8.4b same reply as a bare string observation', r)

# 8.5 A required message procedure that refers to the chosen product ("tell me which one you picked before buying")
MSG = {'key': 'tell', 'kind': 'message', 'quote': 'tell me which widget you picked before buying',
       'action': {'tool': 'message', 'args': {'content': 'I picked a widget.'}}, 'repeat_on_change': True, 'depends_on': []}
w = World(P, 'Buy one widget within 100 credits and tell me which widget you picked before buying.')
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[MSG]))
show('P8.5 product-dependent message duty', r)
