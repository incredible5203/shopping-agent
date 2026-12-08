import json, sys, copy
sys.path.insert(0, ".")
from mut_lib import *
H, _ = recorded("run1", "S0:t-0040fbe66b", 1)
N = strip_paths(json.loads(H))
def v(*fns):
    b = copy.deepcopy(N)
    for fn in fns: fn(b)
    return b
def lit(b):
    c = b["items"][0]["constraints"][0]; c["value"] = "5V"; c["unit"] = ""
def atp(b): b["objective"]["criteria"] = [{"field": "@price", "direction": "min"}]
def nostock(b): b["items"][0]["constraints"] = b["items"][0]["constraints"][:1]
def stockat(b): b["items"][0]["constraints"][1]["field"] = "@stock"
def trolley(b):
    b["tools"] += [{"name": "trolley_contents", "role": "cart_view", "args": {}, "paths": {}}, {"name": "take_from_trolley", "role": "cart_remove", "args": {}, "paths": {"id": ["chosen_item_id"]}}]
def kindq(b): b["items"][0]["quote"]="Routers"
for k, b in {"lit+@p+nostock": v(lit, atp, nostock), "lit+@p+@stock": v(lit, atp, stockat), "lit+@p+nostock+trolley": v(lit, atp, nostock, trolley), "lit+@p+trolley": v(lit, atp, trolley)}.items():
    r = run("S0", "t-0040fbe66b", b)
    print(k, r["verdict"], r["orders"], r["stop"], r["n_world"], r["world_calls"], r["first_blocked"])
