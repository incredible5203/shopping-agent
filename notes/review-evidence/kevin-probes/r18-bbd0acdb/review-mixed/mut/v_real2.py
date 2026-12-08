import json, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
import v_real as V
def src_query(d):
    g = d.get("goals") or {}
    if g.get("budget_source") == "shopper": g["budget_source"] = "query"
    for k in ("tests",):
        for t in (g.get(k) or {}).values():
            if t.get("source") == "shopper": t["source"] = "query"
    return d
def snap(module_holder):
    pass
import r16_live_worlds as r16
CASES = {"t-0040fbe66b": 1, "t-fc0b16b797": 1, "t-20fcb00ff0": 1}
for task, k in CASES.items():
    for name, fn in (("W4 ops+budget_source+objective->payable_total", V.compose(V.x1_norm_ops, src_query, V.x1_norm_objective)),
                     ("W5 ops+budget_source (objective shape kept)", V.compose(V.x1_norm_ops, src_query))):
        # capture installed goals
        import copy
        r = V.run("X1", task, {k: fn})
        print(task, name, [(a[0], (a[1] or '')[:80]) for a in r["applied"]][:3], "world=", r["world_calls"][:5])
# inspect the installed objective in W5 on glasses
mod = r16.load_engine("X1", path=V.ART["X1"])
