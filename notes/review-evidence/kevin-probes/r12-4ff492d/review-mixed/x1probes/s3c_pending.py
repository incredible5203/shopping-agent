import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
for reply, respond in [('Correct.', True), ('Correct.', False), ('Yes.', True)]:
    m = load(); w = RealTF6World('normal', shopper=lambda text, r=reply: r)
    h, ev, px = run(m, w, M.IdealModel(w, 'plain', respond=respond))
    wf = m._captured[-1]
    print(repr(reply), 'model responses emitted=%s' % respond, '-> orders', w.orders, ' pending:', json.dumps(wf.pending, default=str)[:300], ' resolved:', sorted(wf.resolved_sources), ' commitments:', list(wf.response_commitments))
