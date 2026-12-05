"""E8: records paths are fixed at compile time from tool schemas alone (no observation seen). A plausible guess
taken from the TF 'view' description ("variants (sku, current price, current stock)") vs the actual keys."""
import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
def brain_for(c):
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate": return ideal_relate(ctx)
        r = ctx.get("reply"); txt = r.get("reply") if isinstance(r, dict) else r
        if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": []}
        return {"reply": {"answer": "yes", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
    return brain
variants = {
  "exact keys (control)": lambda c: None,
  "variant stock path ['current_stock']": lambda c: c["actions"][1]["records"]["variants"].update(stock=["current_stock"]),
  "variant price path ['current_price']": lambda c: c["actions"][1]["records"]["variants"].update(price=["current_price"]),
  "search rows ['products']": lambda c: c["actions"][0]["records"].update(rows=["products"]),
  "view facts as attributes map (no per-field paths)": lambda c: (c["actions"][1]["records"].pop("fields"), c["actions"][1]["records"].update(attributes=["facts"])),
}
for label, mutate in variants.items():
    c = tf6_contract(); mutate(c)
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), reply_shape="reply_only", replies=["No preference."] * 4)
    proxy, tel, hist = run(mod, w, brain_for(c))
    s = summarize(w, tel, proxy)
    print(f"== {label}: finished={s['finished']} orders={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} blocked={s['blocked']}")
