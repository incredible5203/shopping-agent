"""E12: small max_steps. TF6 normal + approval duty; the cart flow needs inspect_cart/add/inspect_cart/view/message/view/order."""
import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
Q = pv["query"] + " Ask for my approval before ordering."
c = tf6_contract()
c["duties"] = [{"key": "approve", "kind": "approval", "quote": "Ask for my approval before ordering", "action": {"tool": "message", "args": {"content": "May I order?"}}, "depends_on": [], "repeat_on_change": True}]
def brain(purpose, ctx, req):
    if purpose == "compile": return copy.deepcopy(c)
    if purpose == "relate": return ideal_relate(ctx)
    r = ctx.get("reply"); txt = r.get("reply") if isinstance(r, dict) else r
    if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": []}
    return {"reply": {"answer": "yes" if txt.lower().startswith("yes") else "unknown", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
for ms in (30, 12, 11, 10, 9, 8):
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), query=Q, max_steps=ms, replies=["No preference.", "Yes.", "Yes."])
    orig = w.respond
    def respond(env, w=w, orig=orig, ms=ms):
        if env["step"] > ms and env["step"] not in w.responses:
            raise AssertionError("agent exceeded max_steps")
        return orig(env)
    w.respond = respond
    proxy, tel, hist = run(mod, w, brain)
    s = summarize(w, tel, proxy)
    print(f"max_steps={ms:2}: finished={s['finished']} orders={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} blocked={s['blocked']} calls={[x.split(':')[0] for x in s['calls']]}")
