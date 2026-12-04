"""Debug helper: X0 named price rise 2400->2450 after approval; guard reasons (v4 and reviewed v3)."""
import collections
from common7 import old_path
import x0world as A
from p7_e2e_recovery import X0After
for path in (A.X0, old_path('x0')):
    reasons = collections.Counter()
    real = A.load
    def patched(p, real=real, reasons=reasons):
        B = real(p)
        guard = B.LivePlan.guard
        def wrapped(self, name, args, *, steps_left):
            ok, why = guard(self, name, args, steps_left=steps_left)
            if name in ('buy', 'message_shopper'):
                reasons[(name, (args.get('message') or args.get('product_id') or '')[:90], ok, why[:110])] += 1
            return ok, why
        B.LivePlan.guard = wrapped
        return B
    A.load = patched
    w = X0After(lambda r: r.update(price=2450), shopper=A.Shopper(revise_budget=False))
    _, d, t = A.run(w, path=path)
    A.load = real
    print(path.name, [(c['name'], (c['args'].get('message') or c['args'].get('product_id') or c['args'].get('query'))[:30]) for c in w.calls][4:], w.bought)
    for k, n in reasons.items(): print('   ', n, k)
