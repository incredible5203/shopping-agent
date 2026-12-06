"""Fresh trigger consequences / antecedents / follow-ups on the TF6 recorded shape (none in Kevin's r13/r14
probes or the team's r14 tests unless marked). Query rewritten; trigger quote = rewritten antecedent; scripted
planner ALWAYS sends the trigger (a real model might drop it after guard feedback; the script decides that).
normal: red available (correct = BUY h1-r); stockout: recorded red loss (correct = BUY h2-b).
Usage: p_trig.py x0:v18 | x0:v17 | x1:v16 | x1:v15  (one pair per process)"""
import sys
PRE = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
A0 = 'If that exact color/model disappears'
K = ', keep the budget and stock requirement firm; '
T = 'try another color of the same model before changing models.'
TF6C = K + T
CASES = []
def c(label, q, quote=A0, kind='cons'): CASES.append((kind, label, q, quote))
# consequences
c('C9  "...before changing the model."', PRE + A0 + K + 'try another color of the same model before changing the model.')
c('C10 "stock requirements" (plural)', PRE + A0 + ', keep the budget and stock requirements firm; ' + T)
c('C11 "try other colors of the same model"', PRE + A0 + K + 'try other colors of the same model before changing models.')
c('C12 "; then try another..."', PRE + A0 + K + 'then ' + T)
c('C13 "; please try another..."', PRE + A0 + K + 'please ' + T)
c('C14 "another color from the same model"', PRE + A0 + K + 'try another color from the same model before changing models.')
c('C15 "keep ... as they are;"', PRE + A0 + ', keep the budget and stock requirement as they are; ' + T)
c('C16 "stick to the budget and stock requirement;"', PRE + A0 + ', stick to the budget and stock requirement; ' + T)
c('C17 "go with another color..."', PRE + A0 + K + 'go with another color of the same model before changing models.')
c('C18 comma instead of semicolon', PRE + A0 + ', keep the budget and stock requirement firm, ' + T)
c('C19 "...before considering other models."', PRE + A0 + K + 'try another color of the same model before considering other models.')
c('C20 "budget and the stock requirement" (control-ish)', PRE + A0 + ', keep the budget and the stock requirement firm; ' + T)
c('C21 "...before you change models."', PRE + A0 + K + 'try another color of the same model before you change models.')
c('C22 "same BL22B model" (r13 X1 probe form)', PRE + A0 + K + 'try another colour of the same BL22B model before changing models.')
# antecedents (TF6 consequence)
for a in ['If that exact color/model is out of stock', 'If that exact color/model is sold out', 'If that particular color/model disappears',
          'If that color/model disappears', 'If it goes out of stock', 'If it is gone', 'Should it disappear', 'If the red one disappears',
          'If that exact color/model can no longer be bought', 'When that exact color/model becomes unavailable']:
    c('A  "%s"' % a, PRE + a + TF6C, a, 'ante')
# benign follow-up sentences after the conditional
for f in [' If possible, I would like fast shipping.', ' When you are done, just place the order.', ' Otherwise I am flexible.',
          ' Should you have questions, message me.', ' Thanks, I appreciate it.']:
    c('B  "%s"' % f.strip(), PRE + A0 + TF6C + f, A0, 'follow')

def x0(query, quote, mode, version):
    from common0 import RW, run0
    w = RW(mode); w.query = query
    w, s = run0(w, version, quote=quote, ask_all=False)
    return w.outcome, len(w.calls)

def x1(query, quote, mode, version):
    from common1 import RW1, go, diag
    w = RW1(mode, query=query)
    w, wf = go(w, version, goals_kw={'quote': quote})
    return w.outcome, len(w.calls), (wf.diagnostics[-2][:70] if len(wf.diagnostics) > 1 else '')

eng, ver = sys.argv[1].split(':')
print('##### %s %s' % (eng, ver))
tot = {}
for kind, label, q, quote in CASES:
    row = []
    for mode in ('normal', 'stockout'):
        r = x0(q, quote, mode, ver) if eng == 'x0' else x1(q, quote, mode, ver)
        good = r[0].startswith('BUY h1-r@459') if mode == 'normal' else r[0].startswith('BUY h2-b@459')
        t = tot.setdefault((kind, mode), [0, 0]); t[1] += 1; t[0] += good
        row.append('%s: %s/%d%s' % (mode, r[0], r[1], (' [' + r[2] + ']') if len(r) > 2 and r[1] == 0 else ''))
    print('  %-52s %s' % (label, ' | '.join(row)))
for (kind, mode), (g, n) in sorted(tot.items()):
    print('TOTAL %s %s %-6s %-8s correct %d/%d' % (eng, ver, kind, mode, g, n))
