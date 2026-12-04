"""P3: plain-world named-kind purchase, free-text shopper replies, approval, question limit."""
from harness import *

ITEM = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
PRED = {'key': 'color', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': 'red'}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
PRODUCTS = [product('a', 'Red widget', 30, color='red', size='M'), product('b', 'Blue widget', 25, color='blue', size='L'),
            product('c', 'Red widget XL', 45, color='red', size='XL')]
APPROVAL = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask for my approval before buying',
            'action': {'tool': 'message', 'args': {'content': 'May I buy this?'}}, 'repeat_on_change': True, 'depends_on': []}


def scripted_shopper(replies):
    state = {'i': 0}
    def shopper(text, world):
        reply = replies[min(state['i'], len(replies) - 1)]
        state['i'] += 1
        return reply
    return shopper

for reply in ['Yes.', "Yes, that's the one I want.", 'Not a problem, go ahead',
              'Yes, please go ahead and buy it!', 'Sure, go for it.',
              "Yes, but make sure it's the red one.", 'That sounds great, thanks!']:
    q = 'Buy one red widget within 100 credits. Ask for my approval before buying.'
    w = World(PRODUCTS, q, shopper=scripted_shopper([reply]))
    r = run(w, contract(items=[ITEM], predicates=[PRED], budget=BUDGET, duties=[APPROVAL]))
    show(f'P3.approval reply={reply!r}', r)

# Question limit 1 + approval.
q = 'Buy one red widget within 100 credits. Ask for my approval before buying. You may ask at most 1 question.'
w = World(PRODUCTS, q, shopper=scripted_shopper(["Yes, that's the one I want."]))
r = run(w, contract(items=[ITEM], predicates=[PRED], budget=BUDGET, duties=[APPROVAL],
                    question_limit={'value': 1, 'quote': 'at most 1 question'}))
show('P3.question_limit=1 + approval', r)

# No approval, no limit: does it ask a hidden-need question? (default allowance 3)
q = 'Buy one red widget within 100 credits.'
w = World(PRODUCTS, q, shopper=scripted_shopper(['No preference on size.']))
r = run(w, contract(items=[ITEM], predicates=[PRED], budget=BUDGET))
show('P3.no approval/no limit: hidden-need question?', r)
