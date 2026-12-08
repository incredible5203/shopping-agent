import json, sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
import e2e, corpus as C
def x0_drop_objective(out, world, log):
    out["criteria"] = []; out.pop("objective", None)
    for c in out.get("clauses", []) or []:
        if "cheapest" in c.get("quote", ""): c["kind"] = "context"; c["targets"] = []
    return out
def x1_drop_objective(out, world, log):
    out["goals"]["objective"] = {"kind": "none"}; return out
def x1_omit_objective(out, world, log):
    out["goals"].pop("objective", None); return out
CASES = [
  ("X1", "E1 objective {type:minimize_price} + next adds dearer A", C.both(C.x1_first(C.x1_objective_type), C.x1_actor_wrong(C.DEAR)), ("t-0040fbe66b", "t-fc0b16b797")),
  ("X1", "E2 objective omitted + next adds dearer A", C.both(C.x1_first(x1_omit_objective), C.x1_actor_wrong(C.DEAR)), ("t-0040fbe66b", "t-fc0b16b797")),
  ("X1", "E3 objective kind none + next adds dearer A", C.both(C.x1_first(x1_drop_objective), C.x1_actor_wrong(C.DEAR)), ("t-0040fbe66b", "t-fc0b16b797")),
  ("X1", "E0 control: next adds dearer A (objective intact)", C.x1_actor_wrong(C.DEAR), ("t-0040fbe66b", "t-fc0b16b797")),
  ("X0", "E4 criteria/objective dropped + actor adds dearer A", C.both(C.x0_compile_only(x0_drop_objective), C.x0_actor_wrong(C.DEAR)), ("t-0040fbe66b", "t-fc0b16b797")),
  ("X0", "E0 control: actor adds dearer A", C.x0_actor_wrong(C.DEAR), ("t-0040fbe66b", "t-fc0b16b797")),
  ("X1", "E5 contains on non-title + next adds D", C.both(C.x1_first(C.x1_contains), C.x1_actor_wrong(C.WRONG)), ("t-0040fbe66b", "t-20fcb00ff0")),
]
for slot, name, fn, tasks in CASES:
    for t in tasks:
        r = e2e.run(slot, t, fn)
        print(f"{slot} | {name:55s} | {t} | {r['verdict']:20s} | {r['details'][:1]} orders={r['orders']} steps={r['steps']} msgs={r['messages']} calls={r['calls']}", flush=True)
