"""E1: real TF6 tools + recorded observation shapes, ideal (hand-written) compile, cooperative model."""
import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
def brain_factory(contract):
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(contract)
        if purpose == "relate": return ideal_relate(ctx)
        return default_reply(ctx)
    return brain
for label, kw in [("normal/non-exhaustive search", {}),
                  ("stockout-on-add red/non-exhaustive", {"stockout_on_add": {"s-red"}}),
                  ("stockout-on-add red/EXHAUSTIVE (test-suite style)", {"stockout_on_add": {"s-red"}, "exhaustive": True}),
                  ("red sold out from start/non-exhaustive", {"_red_oos": True})]:
    prods = copy.deepcopy(TF6_PRODUCTS)
    if kw.pop("_red_oos", False): prods[0]["variants"][0]["in_stock"] = False
    w = TFWorld(pv, prods, **kw)
    proxy, tel, hist = run(mod, w, brain_factory(tf6_contract()))
    print("==", label); print(json.dumps(summarize(w, tel, proxy), indent=1))
