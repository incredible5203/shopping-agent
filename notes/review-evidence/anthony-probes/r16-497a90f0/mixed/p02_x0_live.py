"""X0 (submitted v19 and current v19) on live-shaped worlds built from the released `mind` traces.
Honest scripted planner/actor (livefx.X0Script); honest shopper using the actual live reply wordings.
Sections: A primary; B planner leaves replies unlabelled (live-like); C reply controls; D cheapest/coverage;
E tool-surface sensitivity (guessed schemas); F each live indifference reply; G first-compile failure; H money reply wording.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from livefx import *
from common import SUB_X0, CUR_X0, ident

T = tasks()
ORDER = ['t-0040fbe66b', 't-0040fbe66b/nofit', 't-3254025544', 't-dea5de2a48', 't-9bcd8e8a37', 't-b47de9595e', 't-43bc201724', 't-cfa0144fb0', 't-a9bf915ffc']
CHEAP = ['t-0040fbe66b', 't-b47de9595e', 't-a9bf915ffc']
for label, path in (('subX0', SUB_X0), ('curX0', CUR_X0)):
    print('\n' + '=' * 100 + '\n# %s %s\n' % (label, ident(path)) + '=' * 100)
    print('\n## A. primary: tools C (cart wording, how_many), unit declared, aisle_name, live replies, honest reply labels')
    for k in ORDER:
        w = LiveWorld(T[k], tools='C'); x0_line('A ' + k, run_x0(path, w), show=True)
    print('\n## B. same, planner does not label indifferent replies (matches the live withdrawal question)')
    for k in ORDER:
        w = LiveWorld(T[k], tools='C'); x0_line('B ' + k, run_x0(path, w, X0Script(w, label_replies=False)), show=False)
    print('\n## C. controls: same worlds, shopper says "No preference." / "Yes."')
    for k in ORDER:
        w = LiveWorld(T[k], tools='C', reply='control'); x0_line('C ' + k, run_x0(path, w), show=False)
    print('\n## D. cheapest tasks (control replies): live shape + claimed coverage vs CONTROL complete metadata; objective omitted (dishonest control)')
    for k in CHEAP:
        w = LiveWorld(T[k], tools='C', reply='control'); x0_line('D live+claimed coverage ' + k, run_x0(path, w, X0Script(w, coverage=True)), show=False)
        w = LiveWorld(T[k], tools='C', reply='control', meta='complete', complete_desc=True); x0_line('D CONTROL complete meta ' + k, run_x0(path, w, X0Script(w, coverage=True)), show=False)
        w = LiveWorld(T[k], tools='C', reply='control'); x0_line('D objective omitted ' + k, run_x0(path, w, X0Script(w, objective=False)), show=False)
    print('\n## E. tool-surface sensitivity on t-9bcd8e8a37 (control replies). All descriptions are GUESSED.')
    for tv in ('A', 'Acart', 'B', 'C'):
        w = LiveWorld(T['t-9bcd8e8a37'], tools=tv, reply='control'); x0_line('E tools=%s' % tv, run_x0(path, w), show=False)
        print('      add tool: %r' % [x['function']['description'] for x in w.tools if x['function']['name'] == w.N['add']][0])
    w = LiveWorld(T['t-9bcd8e8a37'], tools='C', reply='control', unit_declared=False); x0_line('E unit NOT declared in descriptions', run_x0(path, w), show=True)
    w = LiveWorld(T['t-9bcd8e8a37'], tools='C', reply='control', category_key='category'); x0_line("E record key 'category' (aisle value)", run_x0(path, w), show=False)
    print('\n## F. each actual live indifference reply, cola t-3254025544 (labelled / unlabelled), then meaning-question replies')
    for rep in LIVE_INDIFFERENT + ['No preference.']:
        for lab in (True, False):
            w = LiveWorld(T['t-3254025544'], tools='C', reply=rep); x0_line('F %-34r labels=%s' % (rep[:34], lab), run_x0(path, w, X0Script(w, label_replies=lab)), show=False)
    for mr in ('Yes.', 'Yes, I meant I have no preference on that.', LIVE_CONFUSED):
        w = LiveWorld(T['t-3254025544'], tools='C', meaning_reply=mr); x0_line('F meaning reply %r' % mr[:40], run_x0(path, w), show=False)
    print('\n## G. first compile fails (planner returns a schema-invalid patch N times), router goal, control replies')
    for n in (0, 1, 2, 4):
        w = LiveWorld(T['t-0040fbe66b'], tools='C', reply='control'); r = run_x0(path, w, fail_first=n)
        x0_line('G invalid first patches=%d' % n, r, show=False)
        print('      planner request models:', [q[1].split('/')[-1] for q in r.proxy.requests if q[0] == 'planner'][:6])
    for n in (2, 4):
        w = LiveWorld(control_task(goal='I want a router where the input voltage is 5v. I can spend 1500 US cents. In stock, please.'), tools='C', reply='control')
        r = run_x0(path, w, fail_first=n)
        x0_line('G CONTROL goal w/o bootstrap words, invalid=%d' % n, r, show=False)
        print('      calls:', w.short())
    print('\n## B detail: unlabelled cola dialogue (compare live trace t-dea5de2a48/t-0040fbe66b withdrawal question)')
    w = LiveWorld(T['t-3254025544'], tools='C'); x0_line('B-detail t-3254025544', run_x0(path, w, X0Script(w, label_replies=False)), show=True)
    print('\n## H. unresolved money clause t-43bc201724 ("I\'ve got 167 US cents to spend"), control property replies; money reply wording varies')
    for mr in ('No more than {b} US cents.', "{b} US cents is the most I'll pay.", 'Yes, that is my limit: no more than {b} US cents.'):
        w = LiveWorld(T['t-43bc201724'], tools='C', reply='control'); w.money_reply = mr
        x0_line('H money reply %r' % mr, run_x0(path, w), show=False)
