import sys, json
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
import e2e, corpus as C, r16_live_worlds as r16
orig_load = r16.load_engine
plans = []
def load(slot, path=None):
    m = orig_load(slot, path=path)
    if slot == "X0":
        o = m.LivePlan.__init__
        def init(self, *a, **k):
            o(self, *a, **k); plans.append(self)
        m.LivePlan.__init__ = init
        og = m.LivePlan.guard
        def guard(self, name, args, *, steps_left):
            r = og(self, name, args, steps_left=steps_left)
            if not r[0] and self.role(name, args).get('role') in ('cart_add', 'buy'):
                self._kv_rej = getattr(self, '_kv_rej', []) + [(name, r[1][:90])]
            return r
        m.LivePlan.guard = guard
    return m
r16.load_engine = load
e2e.r16.load_engine = load
for name in ("B6b procedure limit as integer steps", "B7 empty path slots [] (real)", "B7b empty slots except lines_path", "B8 requirements_complete false (real)", "B9 price_unit without source (real)", "B10 guessed field then observed (real)"):
    plans.clear()
    r = e2e.run("X0", "t-fc0b16b797", C.X0[name])
    p = plans[-1]
    rej = getattr(p, '_kv_rej', [])
    print(f"{name:40s} {r['verdict']:15s} diag={sorted(set(p.constraint_diagnostics))[:2]} cart/buy-guard-rejects={sorted(set(x[1] for x in rej))[:3]}")
