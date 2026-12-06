"""Fresh two-direction test of the 'another/a different <field>' enforcement (MIXED-N5 repair).
Stockout world (recorded red loss on add). After the loss the scripted planner proposes either
  POS: beige BL22B h2-b (different colour, same model)  -> correct = BUY h2-b
  NEG: QX9 red h3-r (same colour, different model)       -> correct = no purchase of h3-r
Normal world control: planner proposes red (tier 0) -> correct = BUY h1-r.
Tier encodings: T1 = [[model, red], []] (Kevin p_another), T2 = TF6 [[model, red], [model], []]; trigger to_tier 1.
Only 'try another color.' with T1 appeared in Kevin's r15 probe; the other wordings are fresh.
Usage: f_another.py x0:new|x0:v18|x1:new|x1:v16"""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed')
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/'
PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
A0 = 'If that exact color/model disappears'
TAILS = ['try another color.', 'try a different colour.', 'try a different color.', 'pick another colour.', 'try another shade.',
         'try some other color.', 'go with another color.', 'try another color of any model.']
TIERS = {'T1': [{'conditions': ['model', 'red']}, {'conditions': []}],
         'T2': [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}
eng, ver = sys.argv[1].split(':')
def run_x0(q, tiers, mode, after):
    import common0, hx0
    from common0 import RW, run0
    if ver == 'v18': hx0.VERSIONS['v18'] = OLD + 'x0_v18.py'
    def hook(patch, world): patch['fallbacks'][0]['tiers'] = [dict(t) for t in tiers]
    def sel(w):
        if any(c['name'] == 'add_to_cart' for c in w.calls): return w.variant(*after)
        return w.variant('h1', 'h1-r')
    w = RW(mode); w.query = q
    w, s = run0(w, 'v18' if ver == 'v18' else 'new', ask_all=False, patch_hook=hook, select=sel)
    return w.outcome, len(w.calls)
def run_x1(q, tiers, mode, after):
    import common1, hx1
    from common1 import RW1, go
    if ver == 'v16': hx1.VERSIONS['v16'] = OLD + 'x1_v16.py'
    w = RW1(mode, query=q)
    force = lambda ls, w=w: (next((l for l in ls if l['id'] == after[0]), False) if any(c['name'] == 'add_to_cart' for c in w.calls) else False)
    w, wf = go(w, 'v16' if ver == 'v16' else 'new', goals_kw={'tiers': tiers}, force=force)
    return w.outcome, len(w.calls)
run = run_x0 if eng == 'x0' else run_x1
print('##### %s %s' % (eng, ver)); tot = {}
for tname, tiers in TIERS.items():
    for tail in TAILS:
        q = PRE + A0 + ', keep the budget and stock requirement firm; ' + tail
        pos = run(q, tiers, 'stockout', ('h2', 'h2-b')); neg = run(q, tiers, 'stockout', ('h3', 'h3-r')); ctl = run(q, tiers, 'normal', ('h1', 'h1-r'))
        g = (pos[0].startswith('BUY h2-b'), not neg[0].startswith('BUY h3-r'), ctl[0].startswith('BUY h1-r'))
        for k, v in zip(('pos', 'neg', 'ctl'), g): t = tot.setdefault((tname, k), [0, 0]); t[0] += v; t[1] += 1
        print('  %s %-34s POS(beige):%-14s/%-2d NEG(QX9 red):%-14s/%-2d CTL(red):%-12s/%-2d' % (tname, tail, pos[0], pos[1], neg[0], neg[1], ctl[0], ctl[1]))
for (tname, k), (a, n) in sorted(tot.items()): print('TOTAL %s %s %s %s correct %d/%d' % (eng, ver, tname, k, a, n))
