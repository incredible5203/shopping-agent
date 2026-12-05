import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
for reply in ['Correct.', 'Yes, that works.']:
    m = load(); w = RealTF6World('normal', shopper=lambda text, r=reply: r)
    h, ev, px = run(m, w, M.IdealModel(w, 'plain'))
    wf = m._captured[-1]
    print(reply, [ (c['name'], c['args'].get('content','')[:160]) for c in w.calls])
    print('  diag', wf.diagnostics[-4:]); print('  pending', list(wf.pending)[:5], ' response_unknown', list(wf.response_unknown))
