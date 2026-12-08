import sys, json, copy
sys.argv = [sys.argv[0], "frozen"]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
for slot in ("M0", "M1"):
    for role in ("search", "detail", "message", "cart_add", "cart_view", "purchase", "decline", "cart_remove"):
        for key in ("id", "sku", "quantity", "lines", "message"):
            w = L.LiveWorld(M.T["router"], search="complete")
            c = honest_contract(w, slot)
            hit = False
            for a in c["actions"]:
                if a["role"] == role and key not in a.setdefault("slots", {}):
                    a["slots"][key] = []; hit = True
            if not hit: continue
            r = E.e2e(slot, M.P[slot], M.T["router"], [c], world=w)
            if r["verdict"] != "correct":
                print(slot, role, key, "->", r["verdict"], r["n_world"], r["stop"], flush=True)
    print(slot, "done", flush=True)
