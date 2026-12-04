"""Task C recovery on the suite-160-shaped approval world (named kind 'desk lamp', 3 messages): L02 goes out of stock
(or its price rises 2400->2450) on the post-approval refresh. X1 uses batch membership (its repaired legal path);
X0 uses its combined membership+approval question. Also generic-kind X1 for comparison."""
import x1world as B
import x0world as A
from common7 import X0, X1


class X1After(B.SuiteWorld):
    def __init__(self, mutate, **kw):
        super().__init__(**kw); self.mutate = mutate; self.done = False
    def respond(self, envelope):
        if not self.done and self.last_approval and self.last_approval[0] == 'L02' and envelope['action']['name'] == 'view_product':
            self.done = True; self.mutate(self.rows['L02'])
        return super().respond(envelope)


class X0After(A.SuiteWorld):
    def __init__(self, mutate, **kw):
        super().__init__(**kw); self.mutate = mutate; self.done = False
    def respond(self, envelope):
        if not self.done and self.approved == 'L02' and envelope['action']['name'] == 'view_product':
            self.done = True; self.mutate(self.rows['L02']); self.approved = None  # the world's consent was for the old offer
        return super().respond(envelope)


MUT = {'stockout after approval': lambda r: r.update(stock='Out of stock'), 'price rise after approval': lambda r: r.update(price=2450)}
for label, fn in MUT.items():
    w = X0After(fn, shopper=A.Shopper(revise_budget=False))
    _, _, t = A.run(w, path=X0)
    s = A.summary(w, t)
    print('X0 named   %-28s bought=%-7s steps=%-2d msgs=%d planner=%d actor=%d outcome=%s' % (label, s['bought'] or '-', s['steps'], s['messages'], s['planner_calls'], s['actor_calls'], s['outcome']))
    for generic, batch in ((False, True), (True, False)):
        w = X1After(fn, generic=generic, batch_membership=batch, reask_approval=True)
        M, d, t, e, c = B.run(w, path=X1)
        s = B.summary(w, t, e, c)
        print('X1 %-7s %-28s bought=%-7s steps=%-2d msgs=%d model_calls=%d outcome=%s escape=%s' % ('generic' if generic else 'named', label, s['bought'] or '-', s['steps'], s['messages'], s['model_calls'], s['outcome'], s['escape']))
        if not s['bought']:
            print('      questions:', [m[:60] for m, _ in w.shopper.log], '| diags:', s['last_diags'][-1:])
