"""R13: S1-N1 generality. Recorded 10-row TF6 search, plain red purchase, with row-order/id permutations.
Reports steps/inference at limit 30 and the minimum step limit that buys (sweep 5..16)."""
import copy, random
import lib13
from lib13 import A, MP
import p_public_tf6 as P
from harness import run, tf6_contract
class Perm(P.RealTF6):
    def __init__(self, order=None, rename=None, **k):
        super().__init__(**k)
        rows = copy.deepcopy(self.rows)
        if order: rows = [rows[i] for i in order]
        if rename:
            for r in rows:
                old = r["product_id"]; r["product_id"] = rename(old, r)
        self.rows = rows
def go(slot, limit=30, **kw):
    w = Perm(**kw); w.max_steps = limit
    with MP():
        r = run(w, P.HonestTF6(w, tf6_contract(w)), A[slot])
    return r, w
def minimum(slot, **kw):
    for n in range(5, 17):
        if go(slot, limit=n, **kw)[1].orders: return n
    return ">16"
red_last = list(range(1, 10)) + [0]
CASES = {
    "recorded order": {},
    "reversed (red rank 10)": {"order": list(range(9, -1, -1))},
    "red moved to rank 10": {"order": red_last},
    "red rank 5, non-BL22B first": {"order": [6, 7, 8, 9, 0, 1, 2, 3, 4, 5]},
    "ids renamed so red sorts last (zzz)": {"rename": lambda old, r: ("zzz" if r["sku"] == "4547174329-4" else "a") + old},
    "ids renamed so red sorts first, red rank 10": {"order": red_last, "rename": lambda old, r: ("0" if r["sku"] == "4547174329-4" else "9") + old},
    "shuffled seed 7": {"order": random.Random(7).sample(range(10), 10)},
}
for slot in ("S0", "S1"):
    print("=====", slot)
    for label, kw in CASES.items():
        r, w = go(slot, **kw)
        views = [c["args"]["product_id"] for c in w.calls if c["name"] == "view"]
        red_id = next(x["product_id"] for x in w.rows if x["sku"] == "4547174329-4")
        rank_of = {x["product_id"]: i + 1 for i, x in enumerate(w.rows)}
        print(f"  {label:45} {w.outcome[:34]:34} steps={r.steps:2} infer={r.inference:2} min_limit={minimum(slot, **kw)} view_ranks={[rank_of.get(v) for v in views]}")
print("S1 limit-6 trace (recorded order):")
r, w = go("S1", limit=6)
print("  ", w.outcome, r.calls, [ (e.get('event'), e.get('key') or e.get('reason') or e.get('outcome')) for e in r.events if e.get('event') in ('obligation','episode','blocked')][-8:])
r, w = go("S0", limit=6)
print("S0 limit-6:", w.outcome, r.calls)
