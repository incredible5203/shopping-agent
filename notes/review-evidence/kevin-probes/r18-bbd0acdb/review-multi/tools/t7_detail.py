import sys, json, copy
sys.argv = [sys.argv[0], "frozen"]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
def show(name, slot, g, world_kw={}):
    t = M.T[g]; w = L.LiveWorld(t, search="complete", **world_kw)
    c = honest_contract(w, slot); m = M.MUT[name](copy.deepcopy(c), slot)
    r = E.e2e(slot, M.P[slot], t, [m], world=w)
    calls = [(x.get("name"), {k: v for k, v in (x.get("args") or {}).items()}) for x in w.calls]
    print(f"--- {name} {slot} {g} {world_kw}: verdict={r['verdict']} bought={r['bought']} declines={r['declines']}")
    print("   calls:", json.dumps(calls)[:900])
    print("   messages:", json.dumps(w.messages)[:400], "| replies:", json.dumps(getattr(w, 'replies', []))[:400])
    print("   orders:", json.dumps(w.orders)[:300], "| stop:", r["stop"])
for name in ["A1a checkout<->cart_view swap", "A2 cart_add omitted", "A3c placeholder cursor", "B9 empty slot lists", "A4c hard pred dropped, flat legacy", "A4b hard pred dropped+clause context", "A6c pred value 5 unit A"]:
    for slot in ("M0", "M1"):
        show(name, slot, "router")
for name in ["A3d placeholder decline note", "B0 baseline"]:
    for slot in ("M0", "M1"):
        show(name, slot, "router", {"nothing_fits": True})
