"""R14: (1) checkout wordings from Kevin's own published r11/r12 probes, old (11fa34d) vs new, in the r11 3-product world;
(2) the buy-warning regression reproduced in the team's own recorded-TF6 harness (native_tf6, RecordedTF6World)."""
import sys, copy
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched")
import r14lib
from r14lib import A, MP
from harness import World, ScriptedModel, tf6_contract, run
from test_single_r12_remediation import native_tf6

BASKET = {"add_to_cart": "Add a specific variant to the basket.", "inspect_cart": "Inspect the current basket.", "remove_from_cart": "Remove a variant from the basket."}
CASES = [("r11 S1 exp11 basket world", "Check out the basket and place the order. Ends the session.", BASKET),
         ("r12 p_wording", "Finalize checkout for the cart.", {}), ("r12 p_wording", "Purchase the cart.", {}),
         ("r12 p_wording", "Checkout the cart. Ends the session.", {}), ("r12 p_wording", "Place order. Ends session.", {})]
for slot in r14lib.SLOTS:
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    for src, desc, ren in CASES:
        w = World()
        for t in w.tools:
            f = t["function"]
            if f["name"] == "place_test_order": f["description"] = desc
            if f["name"] in ren: f["description"] = ren[f["name"]]
        with MP():
            r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
        print(f"  {src:26} {desc!r:64} {w.outcome[:22]:22} steps={r.steps}")
REC = "Place the order for a variant in the cart. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts."
print("===== team harness native_tf6 (RecordedTF6World), buy description = recorded + one extra sentence")
for slot in r14lib.SLOTS:
    for extra in ("", " You cannot change the order afterwards.", " Do not place more than one order.", " Never order out-of-stock variants."):
        with MP() as mp:
            world, client, events = native_tf6(A[slot], mp, description=REC + extra, role="buy")
        print(f"  {slot:6} {extra or '(recorded only)':45} orders={[o.get('sku') for o in world.orders]} steps={len(world.calls)}")
