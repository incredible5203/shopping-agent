from hx1 import *
import model as M
Q = 'Want BL22B headphones around 459 PHP, in stock.'
class Mdl(M.IdealModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if 'goals' in out:
            out['goals']['tests'].pop('red', None); out['goals']['budget'] = 459; out['goals'].pop('budget_quote', None)
        return out
m = load('new'); w = RealTF6World('normal', query=Q, shopper=lambda t: 'Yes.' if 'identity' in t else 'At most 459 PHP.')
run(m, w, Mdl(w, 'plain')); wf = m._captured[-1]
print(summary(w, wf)); print([d[:150] for d in wf.diagnostics[-6:]])
for k, d in wf.financial_unknown.items(): print('debt', d['quote'], d.get('approximate_target'), 'answered=', k in wf.financial_answers)
print('effective_budget', wf.effective_budget(), 'payable_bounds', wf.payable_bounds([{'id':'h1','sku':'h1-r','quantity':1,'item':'1'}]))
