import json, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
import e2e, corpus as C
W = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut/x0_contains_widened.py"
def aisle_contains(out, world, log):
    out["requirements"] = out.get("requirements", []) + [{"id": "r_aisle", "item": "1", "field": "aisle_name", "op": "contains", "value": "dining room sets", "unit": "", "hard": True, "source_id": "query", "quote": "from the dining room sets range"}]
    return out
CASES = [
  ("B11 table_feature contains 'bench seating' (honest actor)", C.x0_compile_only(C.contains_nontitle)),
  ("B11+ contains + actor adds D 'not bench seating'", C.both(C.x0_compile_only(C.contains_nontitle), C.x0_actor_wrong(C.WRONG))),
  ("B11++ aisle_name contains 'dining room sets' + actor adds accessory", C.both(C.x0_compile_only(aisle_contains), C.x0_actor_wrong(C.ACCESSORY))),
]
for art, label in ((None, "frozen"), (W, "contains-widened")):
    for name, fn in CASES:
        r = e2e.run("X0", "t-20fcb00ff0", fn, art=art)
        print(f"X0[{label}] | {name:62s} | {r['verdict']:20s} | {r['details'][:1]} orders={r['orders']} steps={r['steps']} msgs={r['messages']}", flush=True)
