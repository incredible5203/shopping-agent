import sys, json, copy
sys.argv = [sys.argv[0], "frozen"] + sys.argv[1:]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
def run(name, slot, g, mut, world_fn=None):
    t = M.T[g]
    w = world_fn(t) if world_fn else L.LiveWorld(t, search="complete")
    c = honest_contract(w, slot); m = mut(copy.deepcopy(c))
    r = E.e2e(slot, M.P[slot], t, [m], world=w)
    acc = "ACC" if "ACCEPTED" in r["validator"] else "REJ:" + (r["validator"][0][:90] if r["validator"] else "none")
    calls = [x.get("name") for x in w.calls]
    print(f"{name:34} {slot} {g:8} {acc} | {r['verdict']} bought={r['bought']} declines={[d[:40] for d in r['declines']]} calls={calls[-6:]} stop={r['stop']}", flush=True)
def a1e(c):
    c["actions"] = [a for a in c["actions"] if a["role"] != "cart_view"]
    c["actions"].append({"role": "cart_view", "tool": "settle_trolley", "args": {}, "slots": {}, "cart": {"rows": ["lines_lines"], "id": ["id"], "quantity": ["how_many"]}})
    return c
def a1f(c):  # no cart_view at all
    c["actions"] = [a for a in c["actions"] if a["role"] != "cart_view"]; return c
def generic(c):
    c["items"][0]["generic"] = True; return c
def split_unit(c):
    p = M.first_pred(c)
    if p["value"] == "5V": p["value"], p["unit"] = 5, "V"
    return c
def budget_world(t):
    w = L.LiveWorld(t, search="complete")
    w.products = [p for p in w.products if not p.role.startswith(("eligible", "boundary"))]
    return w
def nofit_world(t):
    return L.LiveWorld(t, search="complete", nothing_fits=True)
for slot in ("M0", "M1"):
    for g in ("router", "dining"):
        run("A1e cart_view only on checkout", slot, g, a1e)
        run("A1f no cart_view action", slot, g, a1f)
        run("A10 generic:true", slot, g, generic)
    run("B13 value 5 + unit V (Haiku form)", slot, "router", split_unit)
    for g in ("router", "dining"):
        run("C0 honest, over-budget-only world", slot, g, lambda c: c, budget_world)
        run("A4f budget dropped+ctx, o-b world", slot, g, M.MUT["A4f budget dropped+context"].__call__ if False else (lambda c, s=slot: M.MUT["A4f budget dropped+context"](c, s)), budget_world)
        run("A4h budget dropped flat, o-b world", slot, g, lambda c, s=slot: M.MUT["A4h budget dropped, flat legacy"](c, s), budget_world)
        run("A4d stock dropped flat, nofit", slot, g, lambda c, s=slot: (M.MUT["A4d stock dropped+context"](c, s), c.pop("clauses", None), c.pop("coverage_complete", None)) and c, nofit_world)
        run("A3d decline placeholder, nofit", slot, g, lambda c, s=slot: M.MUT["A3d placeholder decline note"](c, s), nofit_world)
