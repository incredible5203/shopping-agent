"""X1: repeated-ask bound with VARYING uninformative replies (each reply text differs) and honest 'yes' labels."""
from hx1 import *
import model as M, itertools
class Honest(TModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        for r in out.get('responses', []):
            for p in r['pieces']: p['type'] = 'yes'
        return out
REPLIES = ['Sure, that works.', 'Yeah, fine by me.', 'Looks good to me.', 'That one is okay.', 'Sounds about right.', 'Works for me.', 'Fine, I guess.', 'Okay then.']
for labels, cls in (('honest-yes', Honest), ('ideal', TModel)):
    for v in ('old', 'new'):
        it = itertools.cycle(REPLIES)
        m = load(v); w = RealTF6World('normal', shopper=lambda t: next(it))
        run(m, w, cls(w, lambda q: M.goals('plain', q))); wf = m._captured[-1]
        print('%-10s %-3s orders=%s steps=%d msgs=%d  first4=%s' % (labels, v, w.orders, len(w.calls), len(w.messages), [x[:60] for x in w.messages[:4]]))
