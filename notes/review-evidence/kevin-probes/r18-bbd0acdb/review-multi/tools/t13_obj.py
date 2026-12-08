import sys, json, copy
sys.argv = [sys.argv[0], "frozen"]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
def crit(c, **kw):
    c["objective"]["criteria"][0].update(kw); return c
for slot in ("M0", "M1"):
    for name, mut in [("order:1 (int)", lambda c: crit(c, order=1)), ("direction asc", lambda c: crit(c, direction="asc")), ("field price (no @)", lambda c: crit(c, field="price")),
                      ("direction max (inverted)", lambda c: crit(c, direction="max")), ("objective field @stock (wrong)", lambda c: crit(c, field="@stock"))]:
        t = M.T["router"]; w = L.LiveWorld(t, search="complete")
        c = honest_contract(w, slot); m = mut(copy.deepcopy(c))
        r = E.e2e(slot, M.P[slot], t, [m], world=w)
        print(f"{name:34} {slot} {r['validator'][:1]} | {r['verdict']} bought={r['bought']} {r['details']}", flush=True)
