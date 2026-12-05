"""S1b: isolate the completeness condition: stockout + fallback tiers. Only an all-empty-args search whose response
carries complete/total/returned (fields absent from the real recorded TF6 search) unlocks the tier-1 purchase."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M

class EmptyQueryModel(M.IdealModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if out['next']['tool'] == 'search': out['next']['args'] = {'query': ''}
        return out

for complete in (False, True):
    m = load(); w = RealTF6World('stockout', complete_flag=complete)
    h, ev, px = run(m, w, EmptyQueryModel(w, 'fallback'))
    print('empty-query search, complete_flag=%s -> orders=%s finished=%s steps=%d' % (complete, w.orders, w.finished, len(w.calls)))
