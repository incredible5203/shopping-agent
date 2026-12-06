"""Attribute the stop under faithful 'US cents' encoding: log payable computations."""
import sys, collections
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
for slot in ("S0", "S1", "S0sub"):
    M = A[slot]; log = collections.Counter()
    if hasattr(M, "VerificationFSM"):
        C = M.VerificationFSM; orig = C.payable_total; conv = C.convert
        def pt(self, lines, orig=orig):
            r = orig(self, lines); log[("payable_total", None if r is None else "value")] += 1; return r
        def cv(self, amount, f, t, conv=conv):
            r = conv(self, amount, f, t); log[("convert", repr(f), repr(t), None if r is None else "ok")] += 1; return r
        C.payable_total = pt; C.convert = cv
    else:
        C = M.PrecisionProofs; orig = C.cost; al = C.aligned
        def ct(self, lines, require_quote=True, orig=orig):
            r = orig(self, lines, require_quote); log[("cost", None if r is None else "value")] += 1; return r
        def ag(self, value, unit, al=al):
            r = al(self, value, unit); log[("aligned", repr(value)[:40], repr(unit), None if r is None else "ok")] += 1; return r
        C.cost = ct; C.aligned = ag
    for unit in ("US cents", ""):
        log.clear()
        g = goals16.ALL["shirt_poly"](unit=unit)
        w = live16.LiveWorld(g["query"], g["products"]); base = w.default_shopper
        w.shopper = lambda t, base=base: base(t) if base(t).startswith("Yes") else "No preference."
        m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"])
        with MP():
            r = live16.run(w, m, M)
        print(slot, repr(unit), r.outcome, r.steps, "blocked", sorted(set(r.blocked)))
        for k, v in sorted(log.items(), key=str)[:8]:
            print("    ", k, v)
