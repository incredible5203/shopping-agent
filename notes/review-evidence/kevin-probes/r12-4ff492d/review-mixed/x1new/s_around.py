"""X1 'around 459 PHP' (TF5 shape) with financial_unknown: precise natural answers (fresh)."""
from h import *
Q = 'Want BL22B headphones around 459 PHP, in stock.'
ANSWERS = ['At most 459 PHP.', 'Up to 459 PHP.', 'No more than 459 PHP.', '459 PHP is my maximum.', 'At most 470 PHP.', 'Up to 500 PHP is fine.', 'Between 400 and 470 PHP.', 'Anything up to 459 PHP.']
for ans in ANSWERS:
    row = []
    for v in ('v12', 'v13'):
        class Mdl(Model):
            def propose(self, snap, request):
                out = super().propose(snap, request)
                if 'goals' in out:
                    out['goals']['tests'].pop('red', None); out['goals']['budget'] = None; out['goals'].pop('budget_quote', None)
                    out['financial_unknown'] = [{'source': 'query', 'quote': 'around 459 PHP', 'amount': '459', 'currency': 'PHP'}]
                return out
        m = load(v); w = RealTF6World('normal', query=Q, shopper=lambda t, a=ans: 'Yes.' if 'identity' in t else a)
        run(m, w, Mdl(w, 'plain'))
        row.append('%s:%s/%dmsg' % (v, w.orders[0] if w.orders else 'none', len(w.messages)))
    print('%-28r %s' % (ans, '  '.join(row)))
