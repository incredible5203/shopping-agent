import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld
from test_single_r3_remediation import run_recorded_tf6
for slot in ("S0", "S1"):
    for d in ("Add a variant to the cart (2 units).", "Add a variant to the cart. Adds the variant in pairs."):
        w = DeclaredInsertionWorld(d, 2)
        with MP() as mp:
            _, ev = run_recorded_tf6(A[slot], mp, w)
        print(slot, repr(d)); print("  calls:", [(c["name"], c["args"].get("sku")) for c in w.calls])
        print("  order:", {k: v for k, v in w.orders[-1].items() if k != "purchased_units"} if w.orders else None)
        print("  obs after add:", [o for c, o in zip(w.calls, w.observations) if c["name"] == "add_to_cart"])
