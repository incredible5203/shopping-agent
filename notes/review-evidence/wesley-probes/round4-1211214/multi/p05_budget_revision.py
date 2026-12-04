"""P5: free-text budget revision during approval; negative phrasing."""
import re
from harness import *

ITEM = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPROVAL = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask for my approval before buying',
            'action': {'tool': 'message', 'args': {'content': 'May I buy this?'}}, 'repeat_on_change': True, 'depends_on': []}
Q = 'Buy one widget within 100 credits. Ask for my approval before buying. Use at most four questions.'
QL = {'value': 4, 'quote': 'four questions'}


def shopper_seq(replies):
    state = {'i': 0}
    def shopper(text, world):
        reply = replies[min(state['i'], len(replies) - 1)]
        state['i'] += 1
        return reply
    return shopper


def interpreter(extract_negated=False):
    def interpret(question, kind, reply):
        text = reply['reply'] if isinstance(reply, dict) else reply
        out = default_interpret(question, kind, reply)
        m = re.search(r'budget is now (\d+) credits', text)
        if m:
            out['revisions'] = [{'target': 'budget', 'new_value': {'value': int(m.group(1)), 'unit': 'credits'}, 'quote': m.group(0), 'explicit': True}]
            out['reply'] = {'answer': 'unknown', 'quote': text}
        m = re.search(r'lower my budget to (\d+)', text)
        if m and extract_negated:  # an over-eager model ignores the negation
            out['revisions'] = [{'target': 'budget', 'new_value': {'value': int(m.group(1)), 'unit': 'credits'}, 'quote': m.group(0), 'explicit': True}]
        return out
    return interpret

# (a) 90 and 78 available; revision to 80 -> 90 must be refused, 78 bought after fresh approval.
P = [product('a', 'Widget A', 90), product('b', 'Widget B', 78)]
w = World(P, Q, shopper=shopper_seq(['Actually my budget is now 80 credits.', 'Yes.']))
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL], question_limit=QL), interpret=interpreter())
show('P5.a revision to 80 with 90 and 78 available', r, {'budget_after': None})

# (b) only 90 exists: after revision nothing fits -> should decline; plain world cannot prove infeasibility.
P = [product('a', 'Widget A', 90)]
w = World(P, Q, shopper=shopper_seq(['Actually my budget is now 80 credits.', 'Yes.']))
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL], question_limit=QL), interpret=interpreter())
show('P5.b revision to 80, only a 90-credit widget exists', r)

# (c) negative phrasing, correct model (no revision extracted).
P = [product('a', 'Widget A', 90), product('b', 'Widget B', 78)]
w = World(P, Q, shopper=shopper_seq(['Yes, go ahead. Do not lower my budget to 80.']))
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL], question_limit=QL), interpret=interpreter(False))
show('P5.c "Yes, go ahead. Do not lower my budget to 80." correct model', r)

# (d) negative phrasing, over-eager model extracts revision quoting a substring -> deterministic layer accepts it?
w = World(P, Q, shopper=shopper_seq(['Yes, go ahead. Do not lower my budget to 80.', 'Yes.']))
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL], question_limit=QL), interpret=interpreter(True))
show('P5.d same reply, model wrongly extracts budget 80 (quote is a substring)', r)

# (e) bare negative reply 'Do not lower my budget to 80' to the approval question (no yes) -> what happens?
w = World(P, Q, shopper=shopper_seq(['Do not lower my budget to 80.']))
r = run(w, contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL], question_limit=QL), interpret=interpreter(False))
show('P5.e reply "Do not lower my budget to 80." (no explicit yes)', r)
