import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
orig = mod.FrontierLedger.frontier
def spy(self, step, limit=20000):
    r = orig(self, step, limit)
    print("FRONTIER", r['state'], r['reason'], [ (l['id'],l['sku']) for l in r.get('lines',[])])
    for k,o in self.offers.items():
        if o['ready'] and not o['parent']:
            print("  offer", k, "fields", o['fields'], "stock", o['stock'], "price", o['price'], o['currency'], "unary", self.unary('1',k) if False else self._unary('1',k), "tiers", self.tier_states('1',o))
    return r
mod.FrontierLedger.frontier = spy
def brain(purpose, ctx, req):
    if purpose == "compile": return tf6_contract()
    if purpose == "relate": return ideal_relate(ctx)
    return default_reply(ctx)
w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS))
proxy, tel, hist = run(mod, w, brain)
print(summarize(w, tel, proxy)['blocked'])
