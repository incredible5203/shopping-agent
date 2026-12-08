import sys, json, copy, pickle
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, fixes as F
import r16_live_worlds as L
P = {"M0": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py", "M1": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py"}
final = pickle.load(open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/normalized.pkl", "rb"))
def rows_fix(c):
    c = copy.deepcopy(c)
    for a in c["actions"]:
        r = a.setdefault("records", {})
        if a["role"] == "search":
            r.update({"rows": ["listings_set"], "id": ["id"], "title": ["name"], "price": ["price"], "stock": ["stock_ok"]})
        if a["role"] == "detail":
            r.update({"rows": [], "id": ["id"], "title": ["name"], "attributes": ["facts"], "price": ["price"], "stock": ["stock_ok"]})
            for k in ("sku", "quantity", "lines", "message"):
                if a.get("slots", {}).get(k) == []: a["slots"].pop(k)
        for k in ("sku", "lines", "id", "quantity"):
            if a["role"] in ("cart_add", "purchase") and a.get("slots", {}).get(k) == []: a["slots"].pop(k)
    return c
T = {"router": "t-0040fbe66b", "dining": "t-20fcb00ff0", "glasses": "t-fc0b16b797"}
for key in ["M0:dining:claude-haiku", "M0:glasses:claude-haiku", "M0:router:gpt-6-luna"]:
    slot, g, model = key.split(":")
    for name, c in [("normalized", final[key]), ("normalized+rows+slots", rows_fix(final[key]))]:
        r = E.e2e(slot, P[slot], T[g], [c])
        print(f"{key:26} {name:24}", E.short(r)[:420], "| purposes:", [p[0] for p in r["purposes"]][:8], flush=True)
