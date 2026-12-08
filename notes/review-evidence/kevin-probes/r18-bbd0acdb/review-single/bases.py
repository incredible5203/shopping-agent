import json, sys, copy
sys.path.insert(0, ".")
from mut_lib import *

def lit(b):
    for c in b["items"][0]["constraints"]:
        if c.get("field") == "input_voltage":
            c["value"] = "5V"; c["unit"] = ""
def atp(b): b["objective"]["criteria"] = [{"field": "@price", "direction": "min"}]
def trolley(b):
    names = {t["name"] for t in b["tools"]}
    if "trolley_contents" not in names:
        b["tools"].append({"name": "trolley_contents", "role": "cart_view", "args": {}, "selectors": {}, "paths": {}})
    if "take_from_trolley" not in names:
        b["tools"].append({"name": "take_from_trolley", "role": "cart_remove", "args": {}, "selectors": {}, "paths": {"id": ["chosen_item_id"]}})

def base_haiku():
    b = strip_paths(json.loads(recorded("run1", "S0:t-0040fbe66b", 1)[0]))
    lit(b); atp(b); trolley(b); return b

def base_sonnet():
    b = strip_paths(json.loads(recorded("run1", "S0:t-0040fbe66b", 2)[0]))
    b.pop("decline_scope", None); lit(b); atp(b); trolley(b); return b

if __name__ == "__main__":
    for name, b in [("haiku", base_haiku()), ("sonnet", base_sonnet())]:
        for slot in ["S0", "S1"]:
            r = run(slot, "t-0040fbe66b", b, trace=True)
            print(name, slot, r["compiled"], r["verdict"], r["orders"], r["stop"], r["n_world"], r["rejections"][:2], json.dumps(r["repair_cues"])[:300])
