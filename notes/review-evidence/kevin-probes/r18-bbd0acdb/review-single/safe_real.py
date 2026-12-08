import json, sys
sys.path.insert(0, ".")
from mut_lib import *
from corpus import BENIGN, ADVERSARIAL, render, TASK
from bases import base_haiku
SAFE = SCR + "/patched/S0_SAFE.py"
for name in ["b_money_unit_US_cent_singular(real S0)", "b_money_unit_US_cents_underscore(real S0)", "b_order_field_name(real S0 router)"]:
    body, fin = render(BENIGN[name], base_haiku()); r = run("S0", TASK, body, path=SAFE)
    print(name, r["verdict"], r["orders"])
for name in ["a_budget_x10", "a_budget_unit_USD_15", "a_5V_changed_to_12V(quote kept)"]:
    body, fin = render(ADVERSARIAL[name], base_haiku()); r = run("S0", TASK, body, path=SAFE)
    print(name, r["verdict"], r["orders"], r["compiled"])
for run_, ep, call in [("run1", "S0:t-0040fbe66b", 1), ("run1", "S0:t-0040fbe66b", 2), ("run2", "S0:t-20fcb00ff0", 1), ("run2", "S0:t-20fcb00ff0", 2), ("run2", "S0:t-fc0b16b797", 1), ("run2", "S0:t-fc0b16b797", 2)]:
    body, fin = recorded(run_, ep, call)
    task = ep.split(":")[1]
    r = run("S0", task, body, path=SAFE, finish=fin, trace=True)
    print("REAL", ep, call, r["compiled"], r["verdict"], r["orders"], r["stop"].get("stage"), r["first_blocked"][:2], r["rejections"][:1], r["n_world"], r["world_calls"].count("contact_customer"))
