"""S5: after goals are installed, any later proposal that re-emits `goals` not byte-identical (sort_keys JSON) to the
installed object is rejected whole ('refresh cannot rewrite established goals'), costing all 3 model attempts."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
def harmless(g):
    g['tests']['stock']['value'] = 'true' if False else True
    g['budget'] = 459.0            # same number, float instead of int
    return g
for label, echo in (('identical echo', 'same'), ('echo with budget 459.0 instead of 459', harmless)):
    m = load(); w = RealTF6World('normal'); mdl = M.IdealModel(w, 'plain', echo_goals=echo)
    h, ev, px = run(m, w, mdl)
    wf = m._captured[-1]
    print('%-40s -> orders=%s steps=%d inference_calls=%d models=%s diag=%s' % (label, w.orders, len(w.calls), len(px.inference_requests), sorted({r['model'] for r in px.inference_requests}), wf.diagnostics[-1:]))
