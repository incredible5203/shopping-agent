import json, sys, copy
sys.path.insert(0, ".")
from mut_lib import *
H, _ = recorded("run1", "S0:t-0040fbe66b", 1)
N = strip_paths(json.loads(H))
def v(fn):
    b = copy.deepcopy(N); fn(b); return b
def lit(b):
    c = b["items"][0]["constraints"][0]; c["value"] = "5V"; c["unit"] = ""
def atp(b):
    b["objective"]["criteria"] = [{"field": "@price", "direction": "min"}]
def noorder(b):
    b["objective"]["criteria"][0].pop("order")
variants = {"N": N, "N+lit5V": v(lit), "N+@price": v(atp), "N+noorder": v(noorder), "N+lit+@price": v(lambda b: (lit(b), atp(b))), "N+lit+noorder": v(lambda b: (lit(b), noorder(b)))}
for k, b in variants.items():
    r = run("S0", "t-0040fbe66b", b)
    print(k, r["verdict"], r["orders"], r["stop"], r["n_world"], r["world_calls"].count("contact_customer"), r["first_blocked"])
