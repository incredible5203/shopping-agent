"""'try another color' consequence: the parsed alternative coordinate (color) is recorded but is it enforced?
Planner encodes tiers [[model, red], []] (drops everything in tier 1) and, after the recorded red loss, proposes
QX9 red (same color as the lost item, different model) although beige BL22B is available.
Correct: do not buy QX9 red ('another color'). Usage: p_another.py x0:v18|x0:v17|x1:v16|x1:v15"""
import sys
PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
A0 = 'If that exact color/model disappears'
Q = PRE + A0 + ', keep the budget and stock requirement firm; try another color.'
eng, ver = sys.argv[1].split(':')
if eng == 'x0':
    from common0 import RW, run0
    import hx0
    def hook(patch, world):
        patch['fallbacks'][0]['tiers'] = [{'conditions': ['model', 'red']}, {'conditions': []}]
    def sel(w):
        if any(c['name'] == 'add_to_cart' for c in w.calls): return w.variant('h3', 'h3-r')
        return w.variant('h1', 'h1-r')
    for mode in ('stockout', 'normal'):
        w = RW(mode); w.query = Q
        w, s = run0(w, ver, ask_all=False, patch_hook=hook, select=sel)
        print('x0:%s %-8s -> %s steps=%d calls=%s' % (ver, mode, w.outcome, len(w.calls), [c['name'] + ':' + str(c['args'].get('sku', '')) for c in w.calls][4:]))
else:
    from common1 import RW1, go, diag
    for mode in ('stockout', 'normal'):
        w = RW1(mode, query=Q)
        force = lambda ls, w=w: (next((l for l in ls if l['id'] == 'h3'), False) if any(c['name'] == 'add_to_cart' for c in w.calls) else False)
        w, wf = go(w, ver, goals_kw={'tiers': [{'conditions': ['model', 'red']}, {'conditions': []}]}, force=force)
        print('x1:%s %-8s -> %s steps=%d diag=%s calls=%s' % (ver, mode, w.outcome, len(w.calls), diag(wf), [c['name'] + ':' + str(c['args'].get('sku', '')) for c in w.calls][4:]))
