"""p02 (X0): hidden needs. A scripted shopper discloses a need only when asked about that property
("No preference." otherwise). Three in-budget in-stock candidates; only B meets the hidden need.
Sweeps property location x stated question budget x approval, stated-need controls, model-proposed
and free-form questions, two differing properties at budget 1, and many uniform facts with an
unstated budget. X0 = miners/03_mixed_adaptive/agent.py (loaded by absolute path in x0h.py)."""
import os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x0h, hcat
d = open(x0h.AGENT, 'rb').read(); print('X0', len(d), 'bytes sha256', hashlib.sha256(d).hexdigest()[:12])

def query(phrase='', q=None, approval=False, extra=''):
    s = 'I need a webcam%s at or below 3000 PHP, in stock.%s' % ((' ' + phrase) if phrase else '', extra)
    if approval: s += ' Ask me before placing the order.'
    if q is not None: s += ' You can ask me at most %d question%s.' % (q, '' if q == 1 else 's')
    return s

def row(label, **kw):
    kw.setdefault('read_order', 'after_approval_view' if kw.get('approval') else 'before_approval')
    w = x0h.run(x0h.World(**kw))
    asked = [r.get('field') for r in w.telemetry if r['event'] == 'observed_question']
    texts = [t for _, t in w.messages]
    appr = sum(1 for t in texts if t.startswith('May I place'))
    free = [t[:40] for t in texts if t.startswith('Do you have')]
    infer = sum(1 for r in w.telemetry if r['event'] == 'inference')
    replies = [(f, v) for f, v, _, _ in w.property_replies]
    ep = [r.get('outcome') for r in w.telemetry if r['event'] == 'episode']
    print('%-50s %-44s steps=%2d msgs=%d appr=%d infer=%2d asked=%s replies=%s%s%s' % (label, w.verdict()[:44], len(w.calls), len(w.messages), appr, infer,
          asked, replies, (' free=%s' % free) if free else '', '' if w.finished else ' episode=%s guard=%s' % (ep, (w.feedback[-1] or [''])[-1][:90] if w.feedback else '')))
    return w

print('\n== A. hidden need, no approval: location x stated question budget (None = unstated)')
for loc in ('facts', 'options', 'vattr', 'title'):
    for q in (0, 1, 2, None):
        row('A %-7s q=%s' % (loc, q), products=hcat.catalogue(loc), hidden=hcat.hidden(loc), qlimit=q, query=query(q=q),
            vattr_path=['attributes'] if loc == 'vattr' else None)

print('\n== B. hidden need + stated approval procedure (post-approval refresh via view, see p03)')
for loc in ('facts', 'options'):
    for q in (1, 2, 3, None):
        row('B %-7s q=%s approval' % (loc, q), products=hcat.catalogue(loc), hidden=hcat.hidden(loc), qlimit=q, approval=True, query=query(q=q, approval=True))

print('\n== C. matched controls: the need is stated in the request')
for loc in ('facts', 'options', 'vattr', 'title'):
    st = hcat.stated(loc)
    for q, ap in ((None, False), (1, True)):
        row('C %-7s stated q=%s approval=%s' % (loc, q, ap), products=hcat.catalogue(loc), hidden=hcat.hidden(loc), qlimit=q, approval=ap,
            query=query(st['quote'], q=q, approval=ap), stated=[st], vattr_path=['attributes'] if loc == 'vattr' else None)

print('\n== D. model proposes clarification_candidates for every differing field (incl. variant-level), q=1')
for loc in ('facts', 'options', 'vattr', 'title'):
    row('D %-7s model_asks q=1' % loc, products=hcat.catalogue(loc), hidden=hcat.hidden(loc), qlimit=1, query=query(q=1), model_asks=True,
        vattr_path=['attributes'] if loc == 'vattr' else None)

print('\n== E. model sends its own free-form question through work (variant-level field), q=1 and q=2')
for loc, f in (('options', 'options'), ('vattr', 'cable_length'), ('title', 'microphone')):
    for q in (1, 2):
        row('E %-7s free-form "%s" q=%d' % (loc, f, q), products=hcat.catalogue(loc), hidden=hcat.hidden(loc), qlimit=q, query=query(q=q), free_ask=[f],
            vattr_path=['attributes'] if loc == 'vattr' else None)

print('\n== F. two differing product-level properties, budget 1 (scheduler choice)')
cases = [
    ('F1 hidden mic(1v2) vs mount(3 distinct)', {'mount': ('clip', 'tripod', 'stand')}, {'microphone': 'built-in'}, ''),
    ('F2 hidden mount(3 distinct) vs mic(1v2)', {'mount': ('clip', 'tripod', 'stand')}, {'mount': 'tripod'}, ''),
    ('F3 tie: hidden mic vs autofocus(1v2)', {'autofocus': ('yes', 'no', 'yes')}, {'microphone': 'built-in'}, ''),
    ('F4 tie: hidden autofocus vs mic', {'autofocus': ('yes', 'no', 'yes')}, {'autofocus': 'no'}, ''),
    ('F5 tie + query hint "the microphone matters"', {'autofocus': ('yes', 'no', 'yes')}, {'microphone': 'built-in'}, ' The microphone matters to me.'),
]
for label, extra, hid, hint in cases:
    for q in (1, 2):
        row('%s q=%d' % (label, q), products=hcat.catalogue('facts', extra=extra), hidden=hid, qlimit=q, query=query(q=q, extra=hint))

print('\n== G. unstated budget, 1 differing + 7 uniform facts; step limit sweep')
many = {f: ('x', 'x', 'x') for f in ('colour_depth', 'frame_rate', 'focus', 'lens', 'mount', 'resolution', 'warranty')}
for ms in (12, 14, 16, 20, 30):
    row('G many-facts unstated q, max_steps=%d' % ms, products=hcat.catalogue('facts', extra=many), hidden={'microphone': 'built-in'}, qlimit=None, query=query(), max_steps=ms)
for ms in (8, 10, 12):
    row('G control same catalogue, q=1, max_steps=%d' % ms, products=hcat.catalogue('facts', extra=many), hidden={'microphone': 'built-in'}, qlimit=1, query=query(q=1), max_steps=ms)
