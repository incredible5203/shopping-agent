"""P11: joint optimum with same-seller coupling (enumeration world); unresolved-after-revision loop; uncaught arithmetic escape."""
import copy, re
from harness import *
from p02_mo2 import enum_world, ENUM_DESC

LINE = {'type': 'object', 'properties': {'product_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}},
        'required': ['product_id', 'quantity'], 'additionalProperties': False}
W = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
G = {'key': '2', 'kind': 'gadget', 'quote': 'gadget', 'quantity': 1, 'generic': False}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}

prods = [product('w0', 'Widget 0', 20, seller='A'), product('w1', 'Widget 1', 25, seller='B'),
         product('g0', 'Gadget 0', 30, seller='B'), product('g1', 'Gadget 1', 40, seller='A')]
w = enum_world(prods, 'Buy one widget and one gadget from the same seller, cheapest total, within 100 credits.')
w.tools[3] = tool('buy', 'Buy the listed products. Ends the session.', {'lines': {'type': 'array', 'items': LINE}}, ['lines'])
c = contract(items=[W, G], budget=BUDGET, same_seller={'value': True, 'quote': 'same seller'},
             objective={'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'cheapest total'},
             searches=[('*', '')])
c['actions'][0]['scope'] = {'description_quote': ENUM_DESC, 'total': ['total'], 'has_more': ['has_more']}
pa = next(a for a in c['actions'] if a['role'] == 'purchase')
pa['slots'] = {'lines': ['lines']}; pa['line_slots'] = {'id': ['product_id'], 'quantity': ['quantity']}
r = run(w, c)
show('P11.1 enumeration world: same seller + cheapest joint total (expect w1+g0=55)', r)

# P11.2 after a budget revision, an unresolved approval reply returns True from ask() -> repeated identical approvals
ITEM = W
APPROVAL = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask for my approval before buying',
            'action': {'tool': 'message', 'args': {'content': 'May I buy this?'}}, 'repeat_on_change': True, 'depends_on': []}
replies = ['Actually my budget is now 80 credits.']
def shopper(text, world):
    return replies[0] if len(world.messages) == 1 else 'Hmm, which colour is that one?'
def interp(question, kind, reply):
    text = reply['reply'] if isinstance(reply, dict) else reply
    out = default_interpret(question, kind, reply)
    m = re.search(r'budget is now (\d+) credits', text)
    if m:
        out['revisions'] = [{'target': 'budget', 'new_value': {'value': int(m.group(1)), 'unit': 'credits'}, 'quote': m.group(0), 'explicit': True}]
        out['reply'] = {'answer': 'unknown', 'quote': text}
    return out
w = World([product('a', 'Widget A', 70)], 'Buy one widget within 100 credits. Ask for my approval before buying.', shopper=shopper)
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL]), interpret=interp)
show('P11.2 unresolved approval replies after a budget revision', r)

# P11.3 arithmetic error class not in run_episode's except tuple
w = World([product('a', 'Widget A', '9e999999')], 'Buy two widgets within 100 credits.')
r = run(w, contract(items=[{**W, 'quantity': 2}], budget=BUDGET), telemetry=False)
show('P11.3 listing price 9e999999, quantity 2 (agent_main entrypoint)', r)
