"""E11: compile-validator hard failures for outputs that follow the COMPILE prompt's schema text, which never lists
the allowed clause kinds/targets. Both attempts return the same shape -> zero environment steps."""
import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
q = pv["query"]
def case(label, mutate):
    c = tf6_contract(); mutate(c)
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate": return ideal_relate(ctx)
        return {"reply": {"answer": "yes", "quote": "Yes."}, "revisions": [], "unresolved": [], "clauses": []}
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), reply_shape="reply_only")
    proxy, tel, hist = run(mod, w, brain)
    s = summarize(w, tel, proxy)
    print(f"== {label}: steps={len(s['calls'])} finished={s['finished']} blocked={[b[:150] for b in s['blocked']]}")
case("control (no clauses)", lambda c: None)
case("clause kind 'constraint' for 'in stock'", lambda c: c.update(clauses=[{"quote": "in stock", "span": [q.index("in stock"), q.index("in stock")+8], "kind": "constraint", "targets": ["stock"]}]))
case("clause kind 'budget'", lambda c: c.update(clauses=[{"quote": "at or below 459 PHP", "span": [0, 0], "kind": "budget", "targets": ["budget"]}]))
case("clause target 'fallback' (not an allowed target)", lambda c: c.update(clauses=[{"quote": "try another color of the same model before changing models", "span": [0, 0], "kind": "preference", "targets": ["fallback"]}]))
case("item quantity as string '1'", lambda c: c["items"][0].update(quantity="1"))
case("item kind 'headphone' vs quote 'headphones' (ok) / kind 'headset' (not substring)", lambda c: c["items"][0].update(kind="headset"))
case("model lists an honest open question in unresolved", lambda c: c.update(unresolved=["Is 459 PHP inclusive of shipping?"]))
