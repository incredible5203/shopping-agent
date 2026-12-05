"""Trace M0 small-step flows (Kevin p02/p02b shapes): which product each view reads and the telemetry between calls."""
import sys, copy, json
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M0')
from base import *
QA = 'Buy one widget within 100 credits. Ask for my approval before buying.'
def ca():
    return h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': 'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
Q2 = 'Buy one widget and one gadget within 100 credits.'
def c2(appr=False):
    return h.contract(items=[h.item('1', 'widget'), h.item('2', 'gadget')], budget={'value': 100, 'unit': 'credits', 'quote': 'within 100 credits'}, lines_buy=True,
                      duties=[h.approval_duty('Ask for my approval before buying')] if appr else ())
cases = [('approval m=30', h.World([h.product('a', 'Widget A', 30)], QA, max_steps=30), ca()),
         ('approval m=5', h.World([h.product('a', 'Widget A', 30)], QA, max_steps=5), ca()),
         ('two lines no-appr m=30', h.World([h.product('a', 'Widget A', 30), h.product('g', 'Gadget G', 20, category='gadgets')], Q2, max_steps=30, tools=h.plain_tools(lines_buy=True)), c2(False)),
         ('two lines appr m=30', h.World([h.product('a', 'Widget A', 30), h.product('g', 'Gadget G', 20, category='gadgets')], Q2 + ' Ask for my approval before buying.', max_steps=30, tools=h.plain_tools(lines_buy=True)), c2(True)),
         ('two lines appr m=9', h.World([h.product('a', 'Widget A', 30), h.product('g', 'Gadget G', 20, category='gadgets')], Q2 + ' Ask for my approval before buying.', max_steps=9, tools=h.plain_tools(lines_buy=True)), c2(True))]
for label, w, c in cases:
    r = run(w, c)
    print('==', label, 'fin=', w.finished, 'steps=', len(w.calls))
    print('   acts:', [x['name'] + json.dumps(x['args'], sort_keys=True)[:40] for x in w.calls])
    evs = [e for e in r.events if e.get('event') not in ('inference', 'compiled_object')]
    print('   events:', [(e.get('event'), e.get('reason') or e.get('role') or e.get('purpose') or e.get('tool') or '') for e in evs][:40])
