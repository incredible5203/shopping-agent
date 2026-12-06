"""Diagnostic only: does reverting X1 v17 membership_stamp (price-excluding) to the v16 body restore the v16 refusal
on the view conflict (rows 470 + event 430)? Monkeypatch in memory; repository untouched."""
import sys, copy
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed')
import common1, hx1
from common1 import RW1, go, force_red
from hx1 import TModel, trigger_goals
orig_load = hx1.load
def load(v='new'):
    m = orig_load(v)
    def old_stamp(self, key):
        record = self.listings.get(tuple(key), {})
        return m.encoded({'identity': tuple(key), 'title': record.get('title'), 'attributes': record.get('attributes'), 'category': record.get('category')})
    if '--revert' in sys.argv: m.TransactionWorkflow.membership_stamp = old_stamp
    return m
hx1.load = load
import h1; h1.hx1.load = load
class RModel(TModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if (out.get('next') or {}).get('tool') == 'place_test_order' and not getattr(self.w, 'done', False):
            out['next'] = {'tool': 'view', 'args': {'product_id': 'h1'}}
        return out
class W(RW1):
    def handle(self, name, args):
        fire = name == 'view' and args.get('product_id') == 'h1' and any(l['sku'] == 'h1-r' for l in self.cart) and not getattr(self, 'done', False)
        if fire: self.done = True; self.variant('h1', 'h1-r')[1]['price'] = 470.0
        out = super().handle(name, args)
        if fire:
            out = copy.deepcopy(out); out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True, 'kind': 'price_change', 'new_price': 430.0, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
        return out
w = W('normal'); w, wf = go(w, 'new', model=RModel(w, lambda q: trigger_goals(q)))
print('revert' if '--revert' in sys.argv else 'as-built', w.outcome, len(w.calls), wf.diagnostics[-3:])
