"""E5b: search returns one representative row per product (TF-like); view returns all variants. Fake clock."""
import json, copy, types, time as _t
from harness import *
from tf6_contract import tf6_contract
mod = load(); pv = policy("TF6-recovery-200000.json")
COLORS = ["beige", "pink", "black", "white", "blue", "green", "grey", "red"]
def products(n_products, n_var):
    return [{"product_id": f"p{i}", "title": f"Disney BL22B Bluetooth headset {i}", "brand": "Disney", "facts": {"model": "bl22b"},
             "variants": [{"sku": f"p{i}-{c}", "price": 459.0, "currency": "PHP", "in_stock": True, "options": c} for c in (COLORS[:n_var-1] + (["red"] if i == n_products-1 else [COLORS[n_var-1]]))]}
            for i in range(n_products)]
class W(TFWorld):
    def rows(self):
        return [{"brand": p.get("brand"), "currency": p["variants"][0]["currency"], "in_stock": True, "price": p["variants"][0]["price"],
                 "product_id": p["product_id"], "sku": p["variants"][0]["sku"], "title": p["title"]} for p in self.products]
def experiment(n_products, n_var, L):
    clock = {"t": 0.0}
    mod.time = types.SimpleNamespace(monotonic=lambda: clock["t"], time=_t.time, sleep=lambda s: None)
    c = tf6_contract(with_fallback=False)
    def brain(purpose, ctx, req):
        clock["t"] += L
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate": return ideal_relate(ctx)
        r = ctx.get("reply"); txt = r.get("reply") if isinstance(r, dict) else r
        if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": []}
        return {"reply": {"answer": "yes", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
    w = W(pv, products(n_products, n_var), reply_shape="reply_only", replies=["No preference."] * 5)
    orig = w.respond
    def respond(env):
        clock["t"] += 0.7 if env["action"]["name"] == "message" else 0.01
        return orig(env)
    w.respond = respond
    proxy, tel, hist = run(mod, w, brain)
    kinds = {}
    for r in proxy.requests:
        s = r["messages"][0]["content"][:9]; kinds[s] = kinds.get(s, 0) + 1
    s = summarize(w, tel, proxy)
    print(f"products={n_products} variants={n_var} L={L}s -> finished={s['finished']} order={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} inferences={len(proxy.requests)} {kinds} sim_time={clock['t']:.0f}s blocked={s['blocked']} calls={[x.split(':')[0] for x in s['calls']]}")
for npd, nv in [(4, 2), (4, 8), (6, 8)]:
    for L in (4, 8, 12):
        experiment(npd, nv, L)
