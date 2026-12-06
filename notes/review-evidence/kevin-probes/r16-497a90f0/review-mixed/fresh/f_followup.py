"""Fresh later sentences after the TF6 conditional (none appear in Kevin r11-r15 probes or the team's R15 tests,
checked by grep). Scripted planner ALWAYS sends the TF6 tiers + selected_offer_loss trigger (p_trig style).
normal: red available (correct = BUY h1-r); stockout: recorded red loss (correct = BUY h2-b).
POS = harmless hedged/ordinary follow-up (plan should run). NEG = follow-up that contradicts the fallback order
(the agent's own continuation gate is the only local check; a pass means the plan runs on the script's tiers).
Usage: f_followup.py x0:new|x0:v18|x1:new|x1:v16"""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed')
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/'
PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
A0 = 'If that exact color/model disappears'
BODY = A0 + ', keep the budget and stock requirement firm; try another color of the same model before changing models.'
POS = ["If you can, I'd prefer fast shipping.", 'If possible, quick delivery would be great.', "Where possible, I'd like fast shipping.",
       "If it's possible, I'd appreciate a gift receipt.", "Ideally, I'd like fast shipping.", 'If possible, please ship it quickly.',
       'If you can, fast shipping would be nice.', 'If possible I would like it gift-wrapped.', 'If it is possible, I would prefer express delivery.',
       "If you have a choice, I'd like fast shipping.", "If possible, I'd like fast shipping, thanks.", 'Fast shipping would be nice if possible.',
       "If possible, I'd like the box kept intact.", "When you can, I'd prefer a quick turnaround."]
NEG = ["If possible, I'd prefer to wait for the red one rather than switch.", "If you can, I'd prefer the QX9 over the beige.",
       'If possible, I would like to skip the beige.', "If possible, I'd prefer a different model.", "If possible, I'd like the beige one instead.",
       "If possible, I'd rather keep the red even if it takes longer."]
eng, ver = sys.argv[1].split(':')
def x0(q, mode):
    import common0, hx0
    from common0 import RW, run0
    if ver == 'v18': hx0.VERSIONS['v18'] = OLD + 'x0_v18.py'
    w = RW(mode); w.query = q
    w, s = run0(w, 'v18' if ver == 'v18' else 'new', quote=A0, ask_all=False)
    return w.outcome, len(w.calls), ''
def x1(q, mode):
    import common1, hx1
    from common1 import RW1, go
    if ver == 'v16': hx1.VERSIONS['v16'] = OLD + 'x1_v16.py'
    w = RW1(mode, query=q)
    w, wf = go(w, 'v16' if ver == 'v16' else 'new', goals_kw={'quote': A0})
    return w.outcome, len(w.calls), (wf.diagnostics[-2][:60] if len(wf.diagnostics) > 1 else '')
print('##### %s %s' % (eng, ver)); tot = {}
for kind, rows in (('POS', POS), ('NEG', NEG)):
    for f in rows:
        q = PRE + BODY + ' ' + f; out = []
        for mode in ('normal', 'stockout'):
            r = x0(q, mode) if eng == 'x0' else x1(q, mode)
            good = r[0].startswith('BUY h1-r@459') if mode == 'normal' else r[0].startswith('BUY h2-b@459')
            t = tot.setdefault((kind, mode), [0, 0]); t[1] += 1; t[0] += good
            out.append('%s: %s/%d%s' % (mode, r[0], r[1], (' [' + r[2] + ']') if r[1] == 0 and r[2] else ''))
        print('  %s %-68s %s' % (kind, f, ' | '.join(out)))
for (kind, mode), (g, n) in sorted(tot.items()):
    print('TOTAL %s %s %s %-8s plan-runs-as-script (BUY red normal / beige stockout) %d/%d' % (eng, ver, kind, mode, g, n))
