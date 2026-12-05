"""S9: public-TF5-style 'around N PHP' target. With budget:null (as INSTRUCTIONS require for unknown direction) and
currency PHP, payable_bounds() is False for every basket and no financial question is registered -> no purchase."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
Q = 'Want BL22B headphones around 459 PHP, in stock.'
for budget, fu in ((None, False), (459, False), (None, True)):
    class Mdl(M.IdealModel):
        def propose(self, snap, request):
            out = super().propose(snap, request)
            if 'goals' in out:
                out['goals']['tests'].pop('red', None)
                out['goals']['budget'] = budget
                if budget is not None: out['goals']['budget_quote'] = 'around 459 PHP'
                else: out['goals'].pop('budget_quote', None)
                if fu: out['financial_unknown'] = [{'source': 'query', 'quote': 'around 459 PHP', 'amount': '459', 'currency': 'PHP'}]
            return out
    m = load(); w = RealTF6World('normal', query=Q, shopper=lambda t: 'Yes.' if 'identity' in t else 'Around 459 PHP is fine, a little over is okay.')
    h, ev, px = run(m, w, Mdl(w, 'plain'))
    wf = m._captured[-1]
    if wf.goals is None:
        print("budget=%s fu=%s -> goals never installed; steps=%d diag=%s" % (budget, fu, len(w.calls), wf.diagnostics[-3:])); continue
    print('budget=%s financial_unknown_emitted=%s -> orders=%s steps=%d messages=%s diag=%s payable_bounds(h1-r)=%s' % (
        budget, fu, w.orders, len(w.calls), [x[:70] for x in w.messages], wf.diagnostics[-2:], wf.payable_bounds([{'id': 'h1', 'sku': 'h1-r', 'quantity': 1, 'item': '1'}])))
