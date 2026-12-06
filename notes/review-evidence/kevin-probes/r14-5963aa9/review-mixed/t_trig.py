"""MIXED-N4 generality: fresh honest trigger wordings (antecedent and consequence) on the TF6 recorded
shape. The query is rewritten; the trigger quote is the rewritten antecedent; the fallback quote is the
whole query. normal: red available (expect BUY h1-r). stockout: recorded loss (BUY h2-b if supported)."""
import sys, io, contextlib

PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
TF6C = ', keep the budget and stock requirement firm; try another color of the same model before changing models.'
A0 = 'If that exact color/model disappears'
CASES = [
    ('practice wording', PRE + A0 + TF6C, A0),
    ('A1 "is no longer available"', PRE + 'If that exact color/model is no longer available' + TF6C, 'If that exact color/model is no longer available'),
    ('A2 "runs out"', PRE + 'If that exact color/model runs out' + TF6C, 'If that exact color/model runs out'),
    ('A3 "In case ... disappears"', PRE + 'In case that exact color/model disappears' + TF6C, 'In case that exact color/model disappears'),
    ('A4 "If the red BL22B sells out"', PRE + 'If the red BL22B sells out' + TF6C, 'If the red BL22B sells out'),
    ('A5 "If it disappears"', PRE + 'If it disappears' + TF6C, 'If it disappears'),
    ('C1 "...same model first."', PRE + A0 + ', keep the budget and stock requirement firm; try another color of the same model first.', A0),
    ('C2 "try a different color..."', PRE + A0 + ', keep the budget and stock requirement firm; try a different color of the same model before changing models.', A0),
    ('C3 "... firm and try another ..." (no semicolon)', PRE + A0 + ', keep the budget and stock requirement firm and try another color of the same model before changing models.', A0),
    ('C4 "keep my budget ..."', PRE + A0 + ', keep my budget and stock requirement firm; try another color of the same model before changing models.', A0),
    ('C5 "... before switching models."', PRE + A0 + ', keep the budget and stock requirement firm; try another color of the same model before switching models.', A0),
    ('C6 no retention clause', PRE + A0 + ', try another color of the same model before changing models.', A0),
    ('C7 "..., but if that exact ..." (mid-sentence)', 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B, but if that exact color/model disappears' + TF6C,
     'if that exact color/model disappears'),
    ('C8 "... Thanks!" continuation', PRE + A0 + TF6C + ' Thanks!', A0),
]

def x0(query, quote, mode, version):
    from h0 import LimWorld, quiet_run
    w = LimWorld(mode); w.query = query
    w, tele, _ = quiet_run(w, version, quote=quote, ask_all=False)
    return w.outcome, len(w.calls)

def x1(query, quote, mode, version):
    import h1
    w = h1.W1(mode, query=query)
    w, wf = h1.go(w, version, goals_kw={'quote': quote})
    return ('BUY ' + w.orders[-1]) if w.orders else 'UNFINISHED', len(w.calls), (wf.diagnostics[-2][:60] if len(wf.diagnostics) > 1 else '')

pairs = [a.split(':') for a in sys.argv[1:]] or [['x0', 'new'], ['x1', 'new']]
for eng, ver in pairs:
    print('##### %s %s' % (eng, ver))
    for label, q, quote in CASES:
        row = []
        for mode in ('normal', 'stockout'):
            r = x0(q, quote, mode, ver) if eng == 'x0' else x1(q, quote, mode, ver)
            row.append('%s: %s/%d%s' % (mode, r[0], r[1], (' [' + r[2] + ']') if len(r) > 2 and r[1] == 0 else ''))
        print('  %-46s %s' % (label, ' | '.join(row)))
