"""X1: 'around N' with budget=N and budget_quote (r11 s9 setup): does the new staging duplicate the money question?"""
from hx1 import *
import model as M
Q = 'Want BL22B headphones around 459 PHP, in stock.'
for v in ('new', 'old'):
    for ans in ('At most 459 PHP.', 'At most 470 PHP.'):
        for bq in ('around 459 PHP', None):
            class Mdl(M.IdealModel):
                def propose(self, snap, request):
                    out = super().propose(snap, request)
                    if 'goals' in out:
                        out['goals']['tests'].pop('red', None); out['goals']['budget'] = 459
                        if bq: out['goals']['budget_quote'] = bq
                        else: out['goals'].pop('budget_quote', None)
                    return out
            m = load(v); w = RealTF6World('normal', query=Q, shopper=lambda t, a=ans: 'Yes.' if 'identity' in t else a)
            run(m, w, Mdl(w, 'plain')); wf = m._captured[-1]
            print('%-3s budget_quote=%-16r answer=%-18r -> orders=%s steps=%d money_qs=%s' % (v, bq, ans, w.orders, len(w.calls), [x[:75] for x in w.messages if 'spending' in x]))
