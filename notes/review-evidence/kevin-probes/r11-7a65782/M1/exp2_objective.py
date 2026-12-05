"""E2: any optimization objective (cheapest / pareto) on real TF-style non-exhaustive search tools."""
import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv6 = policy("TF6-recovery-200000.json")
Q = "I need the cheapest headphones at or below 459 PHP, in stock."
def contract(mode):
    c = tf6_contract(query_search="headphones", with_fallback=False)
    c["predicates"] = []
    c["objective"] = {"mode": mode, "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "quote": "cheapest"}
    return c
def brain_factory(c):
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate": return ideal_relate(ctx)
        return default_reply(ctx)
    return brain
for exhaustive in (False, True):
    w = TFWorld(pv6, copy.deepcopy(TF6_PRODUCTS), query=Q, exhaustive=exhaustive)
    proxy, tel, hist = run(mod, w, brain_factory(contract("lexicographic")))
    print("== cheapest, exhaustive=%s" % exhaustive); print(json.dumps(summarize(w, tel, proxy), indent=1))

# TF5-like pareto (refresh max, size max, price min) on monitors
pv5 = policy("TF5-ranking-200000.json")
MON = [{"product_id": "m1", "title": "Monitor A 27in 165Hz", "brand": "X", "facts": {"refresh_rate": "165", "screen_size": "27"},
        "variants": [{"sku": "m1-1", "price": 9000.0, "currency": "PHP", "in_stock": True, "options": "default"}]},
       {"product_id": "m2", "title": "Monitor B 32in 170Hz", "brand": "Y", "facts": {"refresh_rate": "170", "screen_size": "32"},
        "variants": [{"sku": "m2-1", "price": 12599.0, "currency": "PHP", "in_stock": True, "options": "default"}]}]
c5 = tf6_contract(query_search="gaming monitor", with_fallback=False)
c5["items"] = [{"key": "1", "kind": "gaming monitor", "quote": "gaming monitor", "quantity": 1, "generic": False}]
c5["predicates"] = []; c5["budget"] = None
c5["actions"][1]["records"]["fields"] = {"refresh_rate": ["facts", "refresh_rate"], "screen_size": ["facts", "screen_size"]}
c5["objective"] = {"mode": "pareto", "scope": "item", "criteria": [{"field": "refresh_rate", "direction": "max"}, {"field": "screen_size", "direction": "max"}, {"field": "@price", "direction": "min"}],
                   "quote": "do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price"}
w = TFWorld(pv5, MON)
proxy, tel, hist = run(mod, w, brain_factory(c5))
print("== TF5 pareto (real query), non-exhaustive"); print(json.dumps(summarize(w, tel, proxy), indent=1))
