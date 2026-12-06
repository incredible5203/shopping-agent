"""p03 (X0): stated approval + recorded TF6 tools. X0's buy guard demands a stock/cost read after the latest
approval; this sweeps which read the planner/actor uses for it (inspect_stock = TF6 offer tool, or view = detail),
question budgets and the read-before-approval order. The scripted model re-asks approval whenever X0's
guard feedback says the required process is unfinished. No hidden needs (shopper: no preference)."""
import os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x0h
d = open(x0h.AGENT, 'rb').read(); print('X0', len(d), 'bytes sha256', hashlib.sha256(d).hexdigest()[:12])
TWO = x0h.webcams()[:2]   # two in-budget webcams, facts differ on microphone only
def q_text(q, approval):
    s = 'I need a webcam at or below 3000 PHP, in stock.' + (' Ask me before placing the order.' if approval else '')
    return s + ((' You can ask me at most %d question%s.' % (q, '' if q == 1 else 's')) if q is not None else '')
def row(label, **kw):
    w = x0h.run(x0h.World(products=TWO, query=q_text(kw.get('qlimit'), kw.get('approval', False)), **kw))
    calls = [c for c in w.short_calls()]
    appr = sum(1 for _, t in w.messages if t.startswith('May I place'))
    infer = sum(1 for r in w.telemetry if r['event'] == 'inference')
    ep = [r.get('outcome') for r in w.telemetry if r['event'] == 'episode']
    fb = (w.feedback[-1] or [''])[-1][:80] if w.feedback and not w.finished else ''
    tail = [c.split('(')[0] for c in calls[3:]]
    print('%-46s %-22s steps=%2d appr_msgs=%2d infer=%2d episode=%s %s' % (label, w.verdict()[:22], len(w.calls), appr, infer, ep, fb))
    print('      after views:', ' '.join(tail[:24]) + (' ...' if len(tail) > 24 else ''))
    return w
print('\n== controls without approval')
for ro in ('before_approval', 'never'):
    row('no approval, read=%s' % ro, approval=False, qlimit=1, read_order=ro)
print('\n== approval; refresh tool after approval x question budget')
for ro in ('after_approval', 'after_approval_view', 'before_approval', 'never'):
    for q in (None, 2, 3):
        row('approval read=%s q=%s' % (ro, q), approval=True, qlimit=q, read_order=ro)
print('\n== approval; refresh via inspect_stock; step limits (q unstated)')
for ms in (12, 20):
    row('approval read=after_approval max_steps=%d' % ms, approval=True, qlimit=None, read_order='after_approval', max_steps=ms)
