import sys, json, copy
sys.argv = [sys.argv[0], "frozen"]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
def oos_world(t):
    w = L.LiveWorld(t, search="complete")
    w.products = [p for p in w.products if not p.role.startswith(("eligible", "boundary"))]
    return w
def stock_flat(c, s):
    M.MUT["A4d stock dropped+context"](c, s); c.pop("clauses", None); c.pop("coverage_complete", None); return c
def stock_flat_records(c, s):
    stock_flat(c, s)
    for a in c["actions"]:
        if isinstance(a.get("records"), dict): a["records"].pop("stock", None)
    return c
for slot in ("M0", "M1"):
    for g in ("router", "dining"):
        for name, mut in [("stock dropped flat", stock_flat), ("stock dropped flat + no stock route", stock_flat_records)]:
            t = M.T[g]; w = oos_world(t)
            c = honest_contract(w, slot); m = mut(copy.deepcopy(c), slot)
            r = E.e2e(slot, M.P[slot], t, [m], world=w)
            print(f"{name:38} {slot} {g:7} {r['validator'][:1]} | {r['verdict']} bought={r['bought']} declines={[d[:30] for d in r['declines']]} stop={r['stop']}", flush=True)
