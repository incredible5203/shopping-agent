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
def nocursor(b):
    tool(b, "find_goods")["paths"].pop("cursor", None)
def trolley(b):
    b["tools"] += [{"name": "trolley_contents", "role": "cart_view", "args": {}, "paths": {}}, {"name": "take_from_trolley", "role": "cart_remove", "args": {}, "paths": {"id": ["chosen_item_id"]}}]
def glob(b):
    b["objective"]["global"] = True
for k, b in {"lit+nocursor": v(lit, nocursor), "lit+trolley": v(lit, trolley), "lit+nocursor+trolley": v(lit, nocursor, trolley)}.items():
    r = run("S0", "t-0040fbe66b", b)
    print(k, r["verdict"], r["orders"], r["stop"], r["n_world"], r["world_calls"], r["first_blocked"])
