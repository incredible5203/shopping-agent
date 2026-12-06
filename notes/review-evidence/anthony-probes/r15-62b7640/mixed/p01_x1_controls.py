"""a01: positive controls for the harness. Public TF6 shapes; scripted interpreter (model.py).
Each later failure must have one of these as its matched control."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x1common import run, summary, line, agent_identity
from x1worlds import FlexWorld
from x1model import ScriptedModel, base_goals

print(agent_identity())
Q = 'I need BL22B headphones at or below 459 PHP, in stock. I strongly prefer red.'
QA = Q + ' Ask me before you buy.'
def tests():
    return {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'},
            'model': {'item': '1', 'field': 'model', 'op': 'eq', 'value': 'bl22b', 'hard': True, 'quote': 'BL22B'},
            'red': {'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'quote': 'red'}}
pref = lambda l: 0 if (l.get('attributes') or {}).get('options') == 'red' else 1

cases = [
    ('tf6 plain, membership asked', dict(), dict(), 'ask'),
    ('tf6 plain, category bound (no membership question)', dict(category='headphones'), dict(), 'category'),
    ('tf6 + approval duty', dict(query=QA), dict(approval_quote='Ask me before you buy'), 'ask'),
    ('tf6 + approval duty, category bound', dict(query=QA, category='headphones'), dict(approval_quote='Ask me before you buy'), 'category'),
    ('tf6 + approval, questions_limit=2 stated, category', dict(query=QA, category='headphones', questions_limit=2), dict(approval_quote='Ask me before you buy', questions_limit=2), 'category'),
    ('direct-buy (no cart) + approval phase=selection, category', dict(query=QA, category='headphones', purchase_style='direct'), dict(approval_quote='Ask me before you buy', requires_cart=False, duty_phase='selection'), 'category'),
    ('checkout() purchase tool, category', dict(category='headphones', purchase_style='checkout'), dict(), 'category'),
    ('required quantity arg on add+order, qty 1, category', dict(category='headphones', qty_arg=True), dict(), 'category'),
]
for label, wkw, gkw, mem in cases:
    q = wkw.pop('query', Q)
    w = FlexWorld(q, **wkw)
    g = base_goals(q, kind='headphones', quote='BL22B headphones', tests=tests(), **gkw)
    mdl = ScriptedModel(w, g, prefer=pref, membership=mem)
    wf, px, exc = run(w, mdl)
    line(label, summary(w, wf, px, exc), show_calls=True)
