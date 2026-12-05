import json, copy
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
mod = load(); pv = policy("TF6-recovery-200000.json")
Q = pv["query"] + " Ask for my approval before ordering."
c = tf6_contract()
c["duties"] = [{"key": "approve", "kind": "approval", "quote": "Ask for my approval before ordering", "action": {"tool": "message", "args": {"content": "May I order?"}}, "depends_on": [], "repeat_on_change": True}]
seen=[]
def brain(purpose, ctx, req):
    if purpose == "compile": return copy.deepcopy(c)
    if purpose == "relate": return ideal_relate(ctx)
    r = ctx.get("reply"); seen.append((ctx.get("kind"), r))
    txt = r.get("reply") if isinstance(r, dict) else r
    if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": [], "clauses":[{"quote":txt,"kind":"answer","targets":[]}]}
    return {"reply": {"answer": "yes" if txt.lower().startswith("yes") else "unknown", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
orig_ask = mod.BasketFrontierAgent.ask
def ask(self, text, kind, *a, **k):
    r = orig_ask(self, text, kind, *a, **k)
    print("ASK", kind, "->", None if r is None else {x: r.get(x) for x in ('answer','changed')}, "| pending:", [ {k2:v for k2,v in p.items() if k2 in ('target','quote','clause','detail','instruction_residue','attempted')} for p in self.state.pending])
    return r
mod.BasketFrontierAgent.ask = ask
for shape in ("reply_only","string"):
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), query=Q, reply_shape=shape, replies=["No preference.", "Yes.", "Yes.", "Yes."])
    proxy, tel, hist = run(mod, w, brain)
    print(shape, summarize(w, tel, proxy)["blocked"], seen); seen.clear()
