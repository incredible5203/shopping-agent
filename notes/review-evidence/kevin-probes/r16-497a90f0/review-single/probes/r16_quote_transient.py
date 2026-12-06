"""Transient quote error vs payable dead-end (requires_quote True and False). Quote response carries shipping 0 (fee-inclusive tool, total 459 = budget)."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single/probes")
import lib16
from lib16 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run
_argv = sys.argv; sys.argv = [_argv[0], "none"]
from r16_gates import QW, QM
sys.argv = _argv
print(lib16.ident())
class Flaky(QW):
    def __init__(self, desc, fails, fee=0, **k):
        super().__init__(desc, fee, **k); self.fails = fails; self.qn = 0
    def handle(self, name, args):
        if name == "get_quote":
            self.qn += 1
            if self.qn <= self.fails:
                return {"error": "quote service temporarily unavailable, retry"}
            out = super().handle(name, args); out.setdefault("shipping", 0); return out
        return super().handle(name, args)
D = "Get the final payable total for a variant, including shipping."
for rq in (False, True):
    print(f"===== requires_quote={rq}: B = correct (h1-r 459 <= 459)")
    for fails in (0, 1, 2):
        row = []
        for s in SLOTS:
            w = Flaky(D, fails); c = tf6_contract(w); c["rules"]["requires_quote"] = rq
            c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
            with MP():
                r = run(w, QM(w, c), A[s])
            row.append(f"{s}:{'B' if w.orders else '-'}{r.steps}/q{r.calls.count('get_quote')}{'*' if 'payable_scope_unchanged_dead_end' in r.blocked else ''}")
        print(f"  fails={fails}  " + "  ".join(f"{x:16}" for x in row))
print("  (* = payable_scope_unchanged_dead_end emitted)")
