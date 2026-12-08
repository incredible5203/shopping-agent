"""P3: post-compile diagnosis of S0 v24 on the normalised REAL Haiku contracts (router, glasses), with the
matched scripted-contract control. Captures the engine object (read-only wrapper of VerificationFSM.run) and
asks the engine's own predicates at the end: per-listing check(), objective_key(), coverage_complete().
Optional variant: criterion field 'price' -> '@price' (replay layer) to isolate the objective-field blocker.
"""
import copy, json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import p2_chain as P
import rlib
L = rlib.L

CAP = {}
_orig = rlib.load


def load(version):
    module = _orig(version)
    if hasattr(module, "VerificationFSM"):
        run0 = module.VerificationFSM.run

        def run(self):
            CAP["m"] = self
            return run0(self)
        module.VerificationFSM.run = run
    return module


rlib.load = load
P.rlib.load = load


def n_at_price(v, notes):
    obj = v.get("objective")
    for c in obj.get("criteria", []) if isinstance(obj, dict) else []:
        if isinstance(c, dict) and c.get("field") == "price":
            c["field"] = "@price"; notes.append("criterion field price -> @price")


def n_global_true(v, notes):
    obj = v.get("objective")
    if isinstance(obj, dict) and obj.get("global") is False:
        obj["global"] = True; notes.append("objective.global false -> true")


P.NORMS["at_price"] = n_at_price
P.NORMS["global_true"] = n_global_true


def inspect(m):
    out = {}
    try:
        out["objective"] = m.contract.get("objective")
        out["coverage"] = {k: {kk: (sorted(vv) if isinstance(vv, set) else vv) for kk, vv in v.items() if kk in {"ids", "complete", "total", "pages"}} for k, v in m.coverage.items()} if isinstance(m.coverage, dict) else str(m.coverage)[:200]
        out["coverage_complete"] = {i: m.coverage_complete(i) for i in m.items}
        rows = []
        for item in m.items.values():
            for listing in m.listings.values():
                st = m.check(item, listing)
                lines = [(item, listing, item["quantity"])]
                try:
                    key = m.objective_key(lines)
                except Exception as exc:
                    key = f"ERR {type(exc).__name__}"
                rows.append((listing.identifier, listing.price, st.get("status"), {k: v for k, v in st.items() if k in {"unknown", "failed", "reasons", "pending"}}, key))
        out["listings"] = rows
    except Exception as exc:
        out["inspect_error"] = repr(exc)[:300]
    return out


CASES = [("router", "t-0040fbe66b", ["empty_paths", "unit_literal", "unit_rejoin"]),
         ("router+@price", "t-0040fbe66b", ["empty_paths", "unit_literal", "unit_rejoin", "at_price"]),
         ("router+@price+global", "t-0040fbe66b", ["empty_paths", "unit_literal", "unit_rejoin", "at_price", "global_true"]),
         ("glasses", "t-fc0b16b797", ["empty_paths", "unit_literal"]),
         ("glasses+@price", "t-fc0b16b797", ["empty_paths", "unit_literal", "at_price"])]

for label, task, names in CASES:
    world = L.LiveWorld(task, search="complete")
    P.QUERY.clear(); P.QUERY["q"] = world.query
    P.QUERY["schemas"] = {t["function"]["name"]: t["function"]["parameters"].get("properties", {}) for t in world.tools}
    CAP.clear()
    r = rlib.run("S0-v24", task, rows=list(rlib.recorded("S0", task)), transform=P.make_transform(names, False),
                 scripted=P.scripted_for(world), world=world, select="model", trace=False)
    s = rlib.summary(r)
    print("=" * 8, label, "norms:", names)
    print("   world:", s["world_calls"], "orders:", s["orders"], "verdict:", s["verdict"], "episode:", s["episode"])
    print("   messages:", r.world.messages)
    print("   state:", json.dumps(inspect(CAP["m"]), default=str)[:2500] if "m" in CAP else None)

# matched control: the scripted contract on the same goals
for task in ("t-0040fbe66b", "t-fc0b16b797"):
    world = L.LiveWorld(task, search="complete")
    CAP.clear(); P.QUERY.clear()
    r = rlib.run("S0-v24", task, rows=[], scripted=P.scripted_for(world), world=world, script_requests=True, trace=False)
    print("=" * 8, "CONTROL", task, rlib.summary(r)["verdict"], "objective:", CAP["m"].contract.get("objective") if "m" in CAP else None)
