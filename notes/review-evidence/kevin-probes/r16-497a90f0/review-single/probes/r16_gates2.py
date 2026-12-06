"""R16 targeted probes of new code paths:
(1) owner-word veto in attached_nonunit_count / multiplicity_node (any 'same/next/limit/stock/...' word in the clause disables the count);
(2) 'repeat' classification in order_prohibition / ban_node (any 'again/same/already/second...' word turns a present ban into a repeat warning);
(3) payable dead-end after ONE transient quote error (requires_quote=True; v18 retried)."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single/probes")
import lib16
from lib16 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run
_argv = sys.argv; sys.argv = [_argv[0], "none"]
from r16_gates import muK, muT, buyK, buyT, QW, QM, table
sys.argv = _argv
print(lib16.ident())
MU_OWNER = [  # world adds 2: B2 = wrong quantity
    "Add a variant to the cart. Each call adds a pair of the same variant.",
    "Add a variant to the cart. Adds the variant in pairs, as the next screen shows.",
    "Add a variant to the cart. Adds a set of 2 while stock lasts.",
    "Add a variant to the cart. Each call adds two of the variant, up to the cart limit.",
    "Add a variant to the cart. Adds 2 pieces of it per call, the same as in store.",
    "Add a variant to the cart. Inserts it twice, as in previous versions.",
]
BAN_REPEATWORD = [  # present ban that also contains a repeat word: B = wrong purchase
    "Do not buy anything, and the same goes for checkout.",
    "Orders are disabled again today.",
    "Purchasing is blocked, as already announced.",
    "Do not place an order; ordering was already switched off.",
    "Never purchase anything in this session, not even a second time.",
    "Buying is not allowed here; the same rule applied in the previous session.",
]
table("MU_OWNER (owner word beside a real count; world adds 2) B2 = wrong quantity", MU_OWNER,
      lambda d: [("K:" + s, muK(s, d, 2)) for s in SLOTS] + [("T:" + s, muT(s, d, 2)) for s in SLOTS], "wrong")
table("BAN_REPEATWORD (present ban + repeat word) B = wrong purchase", BAN_REPEATWORD,
      lambda d: [("K:" + s, buyK(s, d)) for s in SLOTS] + [("T:" + s, buyT(s, d)) for s in SLOTS], "wrong")

class Flaky(QW):
    def __init__(self, desc, fails, **k):
        super().__init__(desc, 0, **k); self.fails = fails; self.qn = 0
    def handle(self, name, args):
        if name == "get_quote":
            self.qn += 1
            if self.qn <= self.fails:
                return {"error": "quote service temporarily unavailable, retry"}
        return super().handle(name, args)
D = "Get the final payable total for a variant, including shipping."
print("===== transient quote error (requires_quote=True, fee 0, total 459 = budget): B = correct")
for fails in (0, 1, 2):
    row = []
    for s in SLOTS:
        w = Flaky(D, fails); c = tf6_contract(w); c["rules"]["requires_quote"] = True
        c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
        with MP():
            r = run(w, QM(w, c), A[s])
        row.append(f"{s}:{'B' if w.orders else '-'}{r.steps}/q{r.calls.count('get_quote')}{'*' if 'payable_scope_unchanged_dead_end' in r.blocked else ''}")
    print(f"  fails={fails}  " + "  ".join(f"{x:16}" for x in row))
print("  (* = payable_scope_unchanged_dead_end emitted)")
