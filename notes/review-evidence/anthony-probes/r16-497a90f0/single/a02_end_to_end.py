"""A02: 8 real goals end to end, live-shaped world, honest scripted model; 3 engines x description sets.

argv: desc set(s), default "A B". S1 is run with the honest contract (mode in selectors) and with the
matched control (mode values in args).
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from llib import *

sets = sys.argv[1:] or ["A", "B"]
CUR_QUOTE = "All prices are in US cents."
COV_QUOTE = None
cats = catalogs()
for ds in sets:
    surface = Surface(ds)
    print(f"\n=== description set {ds} ===")
    for tid, cat in cats.items():
        goal = GOALS[tid]
        spec = SPECS[tid]
        c = honest_contract(goal, spec["kind"], spec["quote"], spec["conds"], search=spec["search"], surface=surface)
        print(f"\n{tid} expect: {cat['expect']}")
        variants = [("S0sub", c), ("S0cur", c), ("S1cur", c), ("S1cur+args", mode_in_args(c))]
        for label, contract in variants:
            engine = label.split("+")[0]
            w = World(goal, cat["products"], surface, needs=cat["needs"])
            r = run(engine, w, contract, currency_quote=CUR_QUOTE)
            print(fmt(label, r))
