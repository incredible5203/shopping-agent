"""E10: end-to-end ordinary budget phrasings with a fully cooperative model (adds money_uncertainty on the diagnostic
retry) and a cooperative shopper giving a natural, unambiguous answer."""
import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
CASES = [("I need red BL22B headphones, in stock. I can't spend more than 459 PHP.", "can't spend more than 459 PHP", "459 PHP"),
         ("I need red BL22B headphones, in stock. Max 459 PHP.", "Max 459 PHP", "459 PHP"),
         ("I need red BL22B headphones, in stock, with a 459 PHP budget.", "a 459 PHP budget", "459 PHP"),
         ("I need red BL22B headphones at or below 459 PHP, in stock.", None, "at or below 459 PHP")]
for q, gap_quote, bquote in CASES:
    c = tf6_contract(with_fallback=False); c["budget"] = {"value": 459, "unit": "PHP", "quote": bquote}
    c["items"][0]["quote"] = "headphones"
    def brain(purpose, ctx, req, c=c, gap_quote=gap_quote):
        if purpose == "compile":
            out = copy.deepcopy(c)
            if "repair" in ctx and gap_quote: out["money_uncertainty"] = {"quote": gap_quote}
            return out
        if purpose == "relate": return ideal_relate(ctx)
        r = ctx.get("reply"); txt = r.get("reply") if isinstance(r, dict) else r
        if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": []}
        return {"reply": {"answer": "yes", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), query=q, reply_shape="reply_only", replies=["It's a hard upper limit: the total must be at most 459 PHP.", "No preference.", "No preference.", "Yes."])
    proxy, tel, hist = run(mod, w, brain)
    s = summarize(w, tel, proxy)
    print(f"== {q!r}\n   finished={s['finished']} orders={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} compile_calls={sum(r['messages'][0]['content'].startswith('Extract') for r in proxy.requests)} blocked={s['blocked']}")
    print("   messages:", [m[:90] for m in s['messages']])
