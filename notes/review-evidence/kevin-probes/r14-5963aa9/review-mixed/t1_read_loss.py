"""MIXED-N7 X1 twin with asserted delivery: the model inspects stock before every add; red's stockout event
(recorded shape, nested target) is delivered on that pre-add inspect_stock(h1-r). Honest trigger."""
import copy
from h1 import *
class InspectModel(TModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        nxt = out.get('next') or {}
        if nxt.get('tool') == 'add_to_cart':
            sku = nxt['args']['sku']
            if not any(d.get('action', {}).get('tool') == 'inspect_stock' and d['action']['args'].get('sku') == sku for d in snap['sources'].values()):
                out['next'] = {'tool': 'inspect_stock', 'args': copy.deepcopy(nxt['args'])}
        return out
EV = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True, 'kind': 'stockout', 'new_price': None, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
def off(w): w.variant('h1', 'h1-r')[1]['in_stock'] = False
for v in ('new', 'v14'):
    for trig in (True, False):
        w = W1('normal', extra_events=[('inspect_stock', 'h1-r', EV, off)])
        m = InspectModel(w, lambda q, t=trig: trigger_goals(q, trigger=t))
        w, wf = go(w, v, model=m)
        print('[%s] trigger=%-5s -> orders=%s steps=%d delivered=%s diag=%s' % (v, trig, w.orders, len(w.calls), event_steps(w), [d[:70] for d in wf.diagnostics[-2:]]))
        print('      calls:', calls(w))
