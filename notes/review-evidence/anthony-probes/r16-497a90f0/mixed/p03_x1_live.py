"""X1 (current transaction_workflow.v17) on the same live-shaped worlds (livefx), honest scripted interpreter (livefx.X1Model).
Sections mirror p02: A primary; A2 model asks one optional property question (live indifference replies); C reply controls;
D cheapest; E tool-surface sensitivity (guessed schemas); G first-compile failure; H money reply wording.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from livefx import *
from common import CUR_X1, ident

T = tasks()
ORDER = ['t-0040fbe66b', 't-0040fbe66b/nofit', 't-3254025544', 't-dea5de2a48', 't-9bcd8e8a37', 't-b47de9595e', 't-43bc201724', 't-cfa0144fb0', 't-a9bf915ffc']
OPT = {'t-3254025544': 'packaging type', 't-dea5de2a48': 'flavour', 't-9bcd8e8a37': 'color', 't-cfa0144fb0': 'closure'}
path = CUR_X1
print('# curX1', ident(path))
print('\n## A. primary: tools C, unit declared, aisle_name (membership asked), live replies')
for k in ORDER:
    w = LiveWorld(T[k], tools='C'); x1_line('A ' + k, run_x1(path, w), show=True)
print('\n## A2. model also asks one optional property question; each live indifference reply')
for k, f in OPT.items():
    for rep in LIVE_INDIFFERENT:
        w = LiveWorld(T[k], tools='C', reply=rep); x1_line('A2 %s %-30r' % (k, rep[:30]), run_x1(path, w, X1Model(w, ask_optional=f)), show=False)
print('\n## C. controls: shopper says "No preference." / "Yes."')
for k in ORDER:
    w = LiveWorld(T[k], tools='C', reply='control'); x1_line('C ' + k, run_x1(path, w), show=False)
print('\n## D. cheapest tasks: objective omitted (dishonest control); claimed scope on live shape; CONTROL complete metadata + scope')
for k in ('t-0040fbe66b', 't-b47de9595e', 't-a9bf915ffc'):
    w = LiveWorld(T[k], tools='C'); x1_line('D objective omitted ' + k, run_x1(path, w, X1Model(w, objective=False)), show=False)
    w = LiveWorld(T[k], tools='C'); x1_line('D live+claimed scope ' + k, run_x1(path, w, X1Model(w, scope=True)), show=False)
    w = LiveWorld(T[k], tools='C', meta='complete', complete_desc=True); x1_line('D CONTROL complete meta ' + k, run_x1(path, w, X1Model(w, scope=True)), show=False)
print('\n## E. tool-surface sensitivity on t-9bcd8e8a37 (all descriptions GUESSED)')
for tv in ('A', 'Acart', 'B', 'C'):
    w = LiveWorld(T['t-9bcd8e8a37'], tools=tv); x1_line('E tools=%s' % tv, run_x1(path, w), show=False)
    print('      add/order/decline:', [x['function']['description'] for x in w.tools if x['function']['name'] in (w.N['add'], w.N['order'], w.N['decline'])])
w = LiveWorld(T['t-9bcd8e8a37'], tools='C', unit_declared=False); x1_line('E unit NOT declared', run_x1(path, w), show=True)
w = LiveWorld(T['t-0040fbe66b'], tools='C'); x1_line('E router, aisle_name bound as category', run_x1(path, w, X1Model(w, bind_category=True)), show=False)
w = LiveWorld(T['t-9bcd8e8a37'], tools='C'); x1_line('E shirt, aisle_name bound as category', run_x1(path, w, X1Model(w, bind_category=True)), show=True)
print('\n## G. first compile fails N times (schema-invalid goals), shirt goal')
for n in (1, 2, 3, 6, 9):
    w = LiveWorld(T['t-9bcd8e8a37'], tools='C'); r = run_x1(path, w, fail_first=n)
    x1_line('G invalid first proposals=%d' % n, r, show=False)
    print('      request models:', [q[1].split('/')[-1] for q in r.proxy.requests][:10])
print('\n## H. unresolved money clause t-43bc201724, money reply wording varies')
for mr in ('No more than {b} US cents.', "{b} US cents is the most I'll pay.", 'Yes, that is my limit: no more than {b} US cents.'):
    w = LiveWorld(T['t-43bc201724'], tools='C'); w.money_reply = mr
    x1_line('H money reply %r' % mr, run_x1(path, w), show=False)
