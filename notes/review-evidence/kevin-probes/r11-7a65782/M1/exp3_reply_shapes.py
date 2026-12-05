"""E3: approval duty; message observation shapes. Real TF6 message tool ('Send a short message to the shopper.')."""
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
    r = ctx.get("reply")
    if isinstance(r, dict):  # an honest model reading a 2-key dict
        txt = r.get("reply")
        if isinstance(txt, str): return {"reply": {"answer": "yes" if txt.lower().startswith("yes") else "unknown", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
    if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": r}, "clarification": {"status": "no_preference", "quote": r}, "revisions": [], "unresolved": []}
    return default_reply(ctx)
for shape in ("string", "reply_only", "sent_and_reply", "sent_only"):
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), query=Q, reply_shape=shape, replies=["No preference.", "Yes.", "Yes.", "Yes."])
    proxy, tel, hist = run(mod, w, brain)
    s = summarize(w, tel, proxy)
    print("== reply shape", shape, "| finished", s["finished"], "| orders", [o["sku"] for o in s["orders"]], "| blocked", s["blocked"], "| n_calls", len(s["calls"]))
    print("   calls:", [x.split(":")[0] for x in s["calls"]])
