"""A05: which compile/observe outcomes reproduce the LIVE signatures of the submitted S0?

Live: 58/60 episodes = 0 steps with ~2 inference calls; t-fc0b16b797 = one find_goods("prescription glasses")
then stop; t-38edeb49f9 = find_goods("dining room sets"), find_goods("dining room set") then stop.
Part 1: the scripted model returns the SAME deviation on the compile call and on the repair call; count calls/steps.
Part 2: replay the two recorded live search observations (verbatim from feedback) under three observe bindings.
"""
import sys, os, json, copy
sys.path.insert(0, os.path.dirname(__file__))
from llib import *
import a04_compile_deviations as dv   # reuses the deviation table (its module-level sweep output is discarded)

surface = Surface("B")
cat = catalogs()["t-9bcd8e8a37"]
goal = GOALS["t-9bcd8e8a37"]; spec = SPECS["t-9bcd8e8a37"]
base = honest_contract(goal, spec["kind"], spec["quote"], spec["conds"], search=spec["search"], surface=surface)
print("\nPART 1: same deviation on compile and on repair (goal t-9bcd8e8a37, desc B)")
rows = [("D0 honest control", None), ("D18 complete:false (unrepresented duty)", lambda c, g: (c.update(complete=False), c)[1])] + [d for d in dv.DEV if d[0][:3] in ("D1 ", "D2 ", "D4 ", "D6 ", "D7 ", "D13", "D14")]
for label, mut in rows:
    c = mut(copy.deepcopy(base), goal) if mut else base
    for e in ("S0sub", "S0cur"):
        w = World(goal, cat["products"], surface)
        r = run(e, w, c, currency_quote="All prices are in US cents.")
        tasks = [t for t in r.tasks]
        val = [x for x in r.events if x.get("event") == "blocked"]
        print(f"  {label:45s} {e}: steps={r.steps} inference={r.inference} tasks={tasks[:3]} end={r.end.get('reason') or r.end.get('outcome')} blocked={[b.get('reason') for b in val][:3]}")

# ---------------------------------------------------------------- Part 2: replay the recorded live observations
FB = "/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/free/feedback/"
def recorded(ep):
    d = json.load(open(FB + ep + ".json"))["response"]
    return {c["args"]["free_search_for"]: c["observation"] for st in d["interaction"] for c in st["calls"]}

class Replay(World):
    def __init__(self, goal, obs_by_query, surface):
        prods = []
        for o in obs_by_query.values():
            for row in o["listings_set"]:
                if not any(p["id"] == row["id"] for p in prods):
                    prods.append(prod(row["id"], row["name"], row["price"], {"material": "unknown"}, aisle=row["aisle_name"], brand=row["brand"], stock=row["stock_ok"]))
        super().__init__(goal, prods, surface)
        self.rec = obs_by_query
    def handle(self, name, a):
        if name == "find_goods":
            q = a.get("free_search_for")
            return copy.deepcopy(self.rec.get(q, next(iter(self.rec.values()))))
        return super().handle(name, a)

CASES = [("t-fc0b16b797", "08713c8c-3761-4894-8fd8-f390eb8925d0", "prescription glasses", "I want a pair of prescription glasses", "prescription glasses",
          "live: find_goods(prescription glasses) -> stop"),
         ("t-38edeb49f9", "97e5cd26-e492-43e8-8c6d-d6a8035478ad", "dining room set", "Dining room sets for me", "dining room sets",
          "live: find_goods(dining room sets), find_goods(dining room set) -> stop")]
def obs_collection(ctx, r):   # one binding for the whole collection (no per-row index)
    o = ctx["observation"]
    if isinstance(o, dict) and "listings_set" in o:
        r["records"] = [{"path": ["listings_set"], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "price_path": ["price"], "stock_path": ["stock_ok"]}]
    return r
def obs_none(ctx, r):
    o = ctx["observation"]
    if isinstance(o, dict) and "listings_set" in o:
        r["records"] = []
    return r
print("\nPART 2: replay of the two recorded live search observations (desc A; honest compile)")
for tid, ep, kind, quote, search, live in CASES:
    g = GOALS[tid]
    conds = SPECS.get(tid, {}).get("conds", []) if tid in SPECS else [("c1", "material", "eq", "plastic", "the material's got to be plastic", "")]
    c = honest_contract(g, kind, quote, conds, search=search, surface=Surface("A"))
    print(f"  {tid} {live}")
    for label, ov in (("per-row paths (honest)", None), ("collection-level path ['listings_set']", obs_collection), ("no records returned", obs_none)):
        for e in ("S0sub", "S0cur", "S1cur"):
            w = Replay(g, recorded(ep), Surface("A"))
            m_over = ov
            mod = AGENTS[e]
            c = honest_contract(g, kind, quote, conds, search=search, surface=Surface("A"))
            model = Model(w, e, mode_in_args(c) if e == "S1cur" else c)
            if ov:
                orig = model.observe
                model.observe = lambda ctx, orig=orig, ov=ov: ov(ctx, orig(ctx))
            mod.ProxyClient = lambda **k: model
            ev = []
            mod.run_episode(episode(g, w.surface), telemetry=ev)
            calls = [x["name"] + "(" + ",".join(str(v) for v in x["args"].values()) + ")" for x in w.calls]
            print(f"     [{label:40s}] {e} steps={len(w.calls)} inference={len(model.requests)} tasks={model.tasks} calls={calls}")
