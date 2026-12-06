"""A03: instrument S0 (submitted) after a valid compile to find which post-compile gate stops each episode.

Wraps finish / sync_cart / quote / optimum_ready / duty / purchase_scope_restrictions / decline /
semantic_infeasible / search / proposals and logs their return values; also records every blocked event
and the ValueError message caught by run_episode. argv: engine (S0sub|S0cur), desc set, task ids.
"""
import sys, os, traceback, functools
sys.path.insert(0, os.path.dirname(__file__))
from llib import *

engine = sys.argv[1] if len(sys.argv) > 1 else "S0sub"
ds = sys.argv[2] if len(sys.argv) > 2 else "B"
tids = sys.argv[3:] or ["t-9bcd8e8a37", "t-108fbf1075", "t-3254025544"]
mod = AGENTS[engine]
LOG = []
def wrap(name):
    orig = getattr(mod.VerificationFSM, name)
    @functools.wraps(orig)
    def inner(self, *a, **k):
        try:
            out = orig(self, *a, **k)
        except Exception as caught:
            LOG.append(f"step={self.step} {name} RAISED {type(caught).__name__}: {caught}")
            raise
        if name == "proposals":
            LOG.append(f"step={self.step} proposals(allow_unknown={k.get('allow_member_unknown')}) -> {[(r[0], [l.identifier for _, l, _ in r[1]]) for r in out]}")
        elif name == "effect":
            LOG.append(f"step={self.step} effect({a[0]}, {a[1]}) -> {out}")
        else:
            LOG.append(f"step={self.step} {name} -> {out!r}"[:220])
        return out
    setattr(mod.VerificationFSM, name, inner)
for n in ("finish", "sync_cart", "quote", "optimum_ready", "duty", "purchase_scope_restrictions", "decline", "semantic_infeasible", "search", "proposals", "effect", "acquire_missing_quote"):
    wrap(n)
orig_total = mod.VerificationFSM.payable_total

import a06_post_compile as a6
cats = catalogs()
for tid in tids:
    if ds not in DESC_SETS:
        LOG.clear()
        w, model, blocked, calls, ev = a6.go(engine, tid, ds)
        print(f"\n### {engine} row={ds} {tid} expect {cats[tid]['expect']}: {w.outcome} calls={' '.join(calls)}")
        seen = set()
        for row in LOG:
            if row not in seen:
                seen.add(row); print("   ", row)
        for e in ev:
            if e.get("event") in ("blocked", "episode"):
                print("    EVENT", {k: v for k, v in e.items() if k != "family"})
        continue
    surface = Surface(ds)
    cat, spec, goal = cats[tid], SPECS[tid], GOALS[tid]
    c = honest_contract(goal, spec["kind"], spec["quote"], spec["conds"], search=spec["search"], surface=surface)
    LOG.clear()
    w = World(goal, cat["products"], surface, needs=cat["needs"])
    r = run(engine, w, c, currency_quote="All prices are in US cents.")
    print(f"\n### {engine} desc={ds} {tid} expect {cat['expect']}")
    print(fmt(engine, r))
    seen = set()
    for row in LOG:
        key = row
        if key in seen:
            continue
        seen.add(key)
        print("   ", row)
    for e in r.events:
        if e.get("event") in ("blocked", "episode"):
            print("    EVENT", {k: v for k, v in e.items() if k not in ("family",)})
