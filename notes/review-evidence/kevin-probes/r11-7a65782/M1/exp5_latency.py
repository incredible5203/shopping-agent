"""E5: inference count and wall-clock vs internal 270 s deadline, fake clock. Products with several variants each."""
import json, copy, types, time as _t
from harness import *
from tf6_contract import tf6_contract
mod = load(); pv = policy("TF6-recovery-200000.json")
COLORS = ["red", "beige", "pink", "black", "white", "blue", "green", "grey"]
def products(n_products, n_var):
    out = []
    for i in range(n_products):
        out.append({"product_id": f"p{i}", "title": f"Disney BL22B Bluetooth headset {i}", "brand": "Disney", "facts": {"model": "bl22b"},
                    "variants": [{"sku": f"p{i}-{c}", "price": 459.0 - i, "currency": "PHP", "in_stock": True, "options": c} for c in COLORS[:n_var]]})
    # put the red variant only in the LAST product to force several views
    for p in out[:-1]: p["variants"] = [v for v in p["variants"] if v["options"] != "red"] or p["variants"]
    return out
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
    w = TFWorld(pv, products(n_products, n_var), reply_shape="reply_only", replies=["No preference."] * 5)
    orig = w.respond
    def respond(env):
        clock["t"] += 0.7 if env["action"]["name"] == "message" else 0.01
        return orig(env)
    w.respond = respond
    proxy, tel, hist = run(mod, w, brain)
    kinds = {}
    for r in proxy.requests:
        s = r["messages"][0]["content"][:20]; kinds[s] = kinds.get(s, 0) + 1
    s = summarize(w, tel, proxy)
    print(f"products={n_products} variants/product={n_var} latency/infer={L}s -> finished={s['finished']} order={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} inferences={len(proxy.requests)} by_prompt={kinds} sim_time={clock['t']:.0f}s blocked={s['blocked']}")
for npd, nv in [(4, 1), (4, 4), (4, 8)]:
    for L in (3, 6, 10):
        experiment(npd, nv, L)
