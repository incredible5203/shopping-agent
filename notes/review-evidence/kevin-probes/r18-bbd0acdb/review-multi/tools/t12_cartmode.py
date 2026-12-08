import sys, json, copy
sys.argv = [sys.argv[0], "frozen"]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
def haiku_cart(c, qty_slot=True, empty=False):
    for a in c["actions"]:
        if a["role"] == "cart_view":
            a["cart"] = {"rows": ["lines_lines"], "id": ["id"], "sku": [], "quantity": ["how_many"], "mode": "variant_membership", "quote": "Show the current trolley lines and grand_total_cost."}
        if a["role"] == "cart_add":
            if not qty_slot: a["slots"].pop("quantity", None)
            if empty: a["slots"]["quantity"] = []
    return c
for slot in ("M0", "M1"):
    for name, mut in [("cart.mode + add quantity slot (Haiku shape)", lambda c: haiku_cart(c)), ("cart.mode, add quantity slot []", lambda c: haiku_cart(c, empty=True)), ("cart.mode, no add quantity slot", lambda c: haiku_cart(c, qty_slot=False))]:
        t = M.T["router"]; w = L.LiveWorld(t, search="complete")
        c = honest_contract(w, slot); m = mut(copy.deepcopy(c))
        r = E.e2e(slot, M.P[slot], t, [m], world=w)
        print(f"{name:44} {slot} {r['validator'][:1]} | {r['verdict']} bought={r['bought']}", flush=True)
