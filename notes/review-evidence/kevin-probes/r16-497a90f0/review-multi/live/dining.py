"""Catalog/contract for real goal t-6d9462687c (dining room set, solid base, 2200 US cents; non-cheapest) on live-shape tools."""
import copy, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from live_h import *

G = GOALS[16]; Q = G['goal_text']; assert G['task_id'] == 't-6d9462687c'
CAT = [listing('p-1a', 'Qidor Nordic dining table and four chairs set, solid wood base', 'Dining Room Sets', 2100, True, **{'table base': 'solid', 'material': 'wood'}),
       listing('p-2b', 'Qidor pedestal dining table set with chairs', 'Dining Room Sets', 1500, True, **{'table base': 'pedestal', 'material': 'MDF'}),
       listing('p-3c', 'Lenor solid dining room set, 6 seats', 'Dining Room Sets', 2500, True, brand='Lenor', **{'table base': 'solid', 'material': 'oak'}),
       listing('p-4d', 'Lenor compact dining room set, solid trestle', 'Dining Room Sets', 1900, False, brand='Lenor', **{'table base': 'solid', 'material': 'pine'})]

def contract(desc='plain', buy='cart', unit_literal=False, complete=True, strict=False, budget_quote='I can spend 2200 US cents, not a cent over'):
    c = {'complete': complete, 'unresolved': [] if complete else ['How strictly "Only what\'s on the shelf" maps to stock_ok is not stated by any tool description.'],
         'items': [{'key': '1', 'kind': 'dining room set', 'quote': 'dining room sets', 'quantity': 1, 'generic': False}],
         'predicates': [{'key': 'p1', 'item': '1', 'field': 'table base', 'op': 'eq', 'value': 'solid', 'unit': None, 'hard': True, 'quote': 'the table base is solid'}],
         'budget': {'value': 2200, 'unit': 'US cents', 'quote': budget_quote, 'strict': strict},
         'same_seller': None, 'question_limit': {'value': 3, 'quote': 'Total of 3 messages from your side, no more'},
         'objective': {'mode': 'none', 'scope': 'item', 'criteria': []}, 'duties': [], 'clarifications': [], 'requires_quote': False,
         'actions': actions('dining room set', desc=desc, buy=buy, unit_literal=unit_literal)}
    if buy in ('cart', 'cartword'):
        c['requires_cart'] = True
    return c

