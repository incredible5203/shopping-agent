"""S2: any optimisation objective (cheapest / pareto) needs inventory_complete(), unreachable with real search tools."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M

Q = 'I need the cheapest headphones at or below 459 PHP, in stock.'
for complete, empty in ((False, False), (True, False), (True, True)):
    class Mdl(M.IdealModel):
        def propose(self, snap, request):
            out = super().propose(snap, request)
            if empty and out['next']['tool'] == 'search': out['next']['args'] = {'query': ''}
            return out
    m = load(); w = RealTF6World('normal', query=Q, complete_flag=complete)
    h, ev, px = run(m, w, Mdl(w, 'cheapest'))
    wf = m._captured[-1]
    print('cheapest: complete_flag=%s empty_query=%s -> orders=%s finished=%s steps=%d inference=%d' % (complete, empty, w.orders, w.finished, len(w.calls), len(px.inference_requests)))
    print('   calls:', [c['name'] for c in w.calls])
    print('   optimal(h3)=', wf.optimal([{'id': 'h3', 'sku': 'h3-r', 'quantity': 1, 'item': '1'}]), ' diag:', wf.diagnostics[-2:])
