"""Compile acceptance + end-to-end on all 30 real goal_texts, with honest ideal compile outputs.
Tool set: unit-declaring descriptions + direct-buy (best case), and trolley wording (cart) variant.
Usage: p3_sweep30.py [best|trolley|plain|false] [agents...]"""
import sys, collections
sys.path.insert(0, __import__('os').path.dirname(__file__))
from live_h import *
import goals30 as G

mode = sys.argv[1] if len(sys.argv) > 1 else 'best'
names = sys.argv[2:] or ['M0cur', 'M1cur', 'M0sub']
NOPREF = sys.argv[0].endswith('_np.py')
tally = collections.Counter()
for idx in range(30):
    text = GOALS[idx]['goal_text']
    desc, buy, ul, complete = {'best': ('cents', 'direct', True, True), 'trolley': ('cents', 'cart', True, True),
                               'plain': ('plain', 'direct', False, True), 'false': ('cents', 'direct', True, False), 'trolley_nomode': ('cents', 'cart', True, True)}[mode]
    for name in names:
        w = World(G.catalog(idx), text, tools_=tools(desc=desc, buy=buy))
        c = G.contract(idx, actions(G.SPEC[idx][3], desc=desc, buy=buy, unit_literal=ul), complete=complete)
        if buy == 'cart': c['requires_cart'] = True
        if mode == 'trolley_nomode':
            for a in c['actions']:
                if a['role'] == 'purchase': a.pop('cart', None)
        if idx == 20: c['items'][0].update(kind='sweater or cardigan', quote='a new sweater or cardigan')
        r = run(AGENTS[name], w, c)
        accepted = len(w.calls) > 0 or compiles(r) == 1
        outcome = 'order:' + ','.join(sum(w.orders, [])) if w.orders else ('decline' if w.declined else 'stop')
        right = w.orders == [['p-a1']]
        tally[(name, 'compile_ok' if accepted else 'compile_fail')] += 1
        tally[(name, 'right_order' if right else ('wrong_order' if w.orders else outcome.split(':')[0]))] += 1
        print(f"[{name}] goal{idx:02d} {GOALS[idx]['task_id']} len={len(text)} | compiles={compiles(r)} env={len(w.calls)} msgs={len(w.messages)} {outcome} right={right} stop={stops(r)[-1:]}", flush=True)
        if repairs(r):
            print('      repair:', [str(x)[:200] for x in repairs(r)][:2], flush=True)
        for m, rep in list(zip(w.messages, w.replies))[:3]:
            print(f'      msg: {m[:150]!r} -> {rep[:60]!r}', flush=True)
for k in sorted(tally):
    print('SUMMARY', mode, k, tally[k], 'of 30')
