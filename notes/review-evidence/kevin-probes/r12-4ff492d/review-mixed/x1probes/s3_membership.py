"""S3: named (non-generic) item kind requires a shopper 'membership' Yes for the exact SKU before any purchase.
(a) world without a message tool; (b) request with a zero question budget; (c) natural affirmative replies."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M

m = load(); w = RealTF6World('normal', drop_tools=('message',))
h, ev, px = run(m, w, M.IdealModel(w, 'plain'))
wf = m._captured[-1]
print('(a) no message tool -> orders=%s finished=%s steps=%d calls=%s' % (w.orders, w.finished, len(w.calls), [c['name'] for c in w.calls]))
print('    eligible(h1-r)=', wf.eligible('1', ('h1', 'h1-r')), ' eligible(h1-r, membership=False)=', wf.eligible('1', ('h1', 'h1-r'), membership=False), ' diag:', wf.diagnostics[-2:])

Q = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. Please do not message me.'
m = load(); w = RealTF6World('normal', query=Q)
h, ev, px = run(m, w, M.IdealModel(w, 'plain', questions_limit=0))
wf = m._captured[-1]
print('(b) questions_limit=0 -> orders=%s finished=%s steps=%d calls=%s diag=%s' % (w.orders, w.finished, len(w.calls), [c['name'] for c in w.calls], wf.diagnostics[-2:]))

for reply in ['Yes.', 'Yes, that works.', 'Yes, those are the headphones I want.', 'Yes, that is a pair of headphones.', 'Yep, that one meets my needs.', 'That one is fine.', 'Correct.', 'Sounds good!', 'Yes, it does.']:
    m = load(); w = RealTF6World('normal', shopper=lambda text, r=reply: r)
    h, ev, px = run(m, w, M.IdealModel(w, 'plain'))
    wf = m._captured[-1]
    print('(c) membership reply %-42r -> orders=%s steps=%d msgs=%d membership=%s' % (reply, w.orders, len(w.calls), len(w.messages), {k[1][1]: v[1] for k, v in wf.membership.items()}))
