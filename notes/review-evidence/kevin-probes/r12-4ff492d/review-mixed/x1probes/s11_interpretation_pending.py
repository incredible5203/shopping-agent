"""S11: one observation that exceeds bounded_tree (here: a deeply nested 'facts' blob on an unrelated product view)
adds pending['interpretation:N'], which nothing ever removes; purchase/decline then stay blocked for the episode."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
class DeepWorld(RealTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'view' and args.get('product_id') == 'h3':
            blob = 'x'
            for _ in range(45): blob = {'n': blob}
            out['facts']['spec_sheet'] = blob
        return out
m = load(); w = DeepWorld('normal')
run(m, w, M.IdealModel(w, 'plain'))
wf = m._captured[-1]
print('calls:', [c['name'] for c in w.calls], ' orders:', w.orders, ' pending keys:', list(wf.pending), ' diag:', wf.diagnostics[-2:])

class OnceModel(M.IdealModel):
    viewed = set()
    def propose(self, snap, request):
        snap = dict(snap); snap['listings'] = [l for l in snap['listings'] if not (l['id'] in self.viewed and not l.get('opened'))]
        out = super().propose(snap, request)
        if out['next']['tool'] == 'view': self.viewed.add(out['next']['args']['product_id'])
        return out
m = load(); w = DeepWorld('normal')
run(m, w, OnceModel(w, 'plain'))
wf = m._captured[-1]
print('view-once model -> calls:', [c['name'] for c in w.calls], ' orders:', w.orders, ' pending keys:', list(wf.pending), ' diag:', wf.diagnostics[-1:])
