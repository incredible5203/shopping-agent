"""E6: fault injection on the otherwise-successful TF6 normal episode (ideal compile/relate/reply)."""
import json, copy
from types import SimpleNamespace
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
FAIL = SimpleNamespace(data=None, error={"kind": "network", "status": None, "body": "no response (network error or timeout)"})
def go(label, world=None, **kw):
    w = world or TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), query=Q, replies=["No preference.", "Yes.", "Yes."])
    proxy, tel, hist = run(mod, w, brain, **kw)
    s = summarize(w, tel, proxy)
    print(f"== {label}: finished={s['finished']} orders={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} inferences={s['inferences']} blocked={s['blocked']}")
    print("   calls:", [x.split(':')[0] for x in s['calls']])
    return w, proxy, tel
go("baseline")
# 1) the approval reply interpretation: both inference attempts fail transiently -> whole episode aborted
def fail_reply_infer(n, req):
    ctx = json.loads(req["messages"][-1]["content"])
    if ctx.get("kind") == "approval": return FAIL
go("approval-reply inference fails on both attempts", infer_fail=fail_reply_infer)
# 2) compile: both attempts return malformed JSON (finish_reason=length)
def length_compile(n, req):
    if req["messages"][0]["content"].startswith("Extract"):
        return SimpleNamespace(data={"model": req["model"], "choices": [{"finish_reason": "length", "message": {"content": "{\"complete\": true, \"items\": ["}}], "usage": {"cost": 0.01}}, error=None)
go("compile truncated twice (finish_reason=length)", infer_fail=length_compile)
# 3) one env call (the add_to_cart) times out twice at transport level
def env_fail(n, env):
    if env["action"]["name"] == "add_to_cart": return FAIL
go("add_to_cart transport failure x2", env_fail=env_fail)
# 4) purchase returns an error observation (documented: invalid calls 'return an error observation and don't run')
class OrderErrOnce(TFWorld):
    def handle(self, name, a):
        if name == "place_test_order" and not getattr(self, "_err", False):
            self._err = True; return {"error": "order could not be placed: please retry"}
        return super().handle(name, a)
go("purchase returns error observation once (did not run)", world=OrderErrOnce(pv, copy.deepcopy(TF6_PRODUCTS), query=Q, replies=["No preference.", "Yes.", "Yes."]))
