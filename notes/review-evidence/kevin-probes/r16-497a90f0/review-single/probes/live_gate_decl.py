import sys, collections
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
DECL = "All prices are in US cents."
for slot in ("S0", "S1"):
    M = A[slot]; log = collections.Counter()
    if slot == "S0":
        C = M.VerificationFSM; conv = C.convert; oc = C.observe_cost
        def cv(self, amount, f, t, conv=conv):
            r = conv(self, amount, f, t); log[("convert", f, t, r is not None, self.step)] += 1; return r
        C.convert = cv
    else:
        C = M.PrecisionProofs; al = C.aligned
        def ag(self, value, unit, al=al):
            r = al(self, value, unit); log[("aligned", str(value)[:30], unit, r is not None, self.step)] += 1; return r
        C.aligned = ag
    g = goals16.ALL["shirt_poly"]()
    d = {k: live16.DESC[k] + " " + DECL for k in ("find_goods", "detail_product", "trolley_contents", "put_in_trolley")}
    w = live16.LiveWorld(g["query"], g["products"], tools=live16.live_tools(d)); base = w.default_shopper
    w.shopper = lambda t, base=base: base(t) if base(t).startswith("Yes") else "No preference."
    m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"], declare_currency=DECL)
    with MP():
        r = live16.run(w, m, M)
    print(slot, r.outcome, r.calls, sorted(set(r.blocked)))
    for k in sorted({(k[0], k[2] if slot=="S0" else k[2], k[1] if slot=="S0" else "", k[3]) for k in log}): print("   ", k)
    print("   last-step entries:", sorted([k for k in log if k[-1] >= r.steps-2], key=str)[:6])
