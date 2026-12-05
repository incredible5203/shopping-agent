"""Kevin M1 exp8 on TF6 shapes, with (a) Kevin's non-cooperating relate and (b) a relate that answers record_binding_request."""
import sys, json, copy
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M1')
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
import harness
pv = policy("TF6-recovery-200000.json")
TRUTH=tf6_contract()
def truth_for(role):
    return next(a for a in TRUTH['actions'] if a['role']==role)['records']
def brain_for(c,coop):
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate":
            out=ideal_relate(ctx)
            rb=ctx.get('record_binding_request')
            if rb and coop:
                recs=copy.deepcopy(rb['records']); t=truth_for(rb['role'])
                for route in rb['missing']:
                    if route[0]=='variants': recs['variants'][route[-1]]=copy.deepcopy(t['variants'][route[-1]])
                    else: recs[route[-1]]=copy.deepcopy(t[route[-1]])
                out['record_binding']={'source':ctx['source'],'tool':rb['tool'],'role':rb['role'],'records':recs}
            return out
        r = ctx.get("reply"); txt = r.get("reply") if isinstance(r, dict) else r
        if ctx.get("kind") == "preference": return {"reply": {"answer": "unknown", "quote": txt}, "clarification": {"status": "no_preference", "quote": txt}, "revisions": [], "unresolved": []}
        return {"reply": {"answer": "yes", "quote": txt}, "revisions": [], "unresolved": [], "clauses": []}
    return brain
variants = {
  "variant stock path ['current_stock']": lambda c: c["actions"][1]["records"]["variants"].update(stock=["current_stock"]),
  "variant price path ['current_price']": lambda c: c["actions"][1]["records"]["variants"].update(price=["current_price"]),
  "search rows ['products']": lambda c: c["actions"][0]["records"].update(rows=["products"]),
}
for path in ('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py','/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'):
    harness.AGENT=harness.Path(path)
    mod=load()
    for label, mutate in variants.items():
        for coop in (False,True):
            c = tf6_contract(); mutate(c)
            w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), reply_shape="reply_only", replies=["No preference."] * 4)
            proxy, tel, hist = run(mod, w, brain_for(c,coop))
            s = summarize(w, tel, proxy)
            ev=[t.get('event') for t in tel if 'record' in str(t.get('event'))]
            print(f"{path.split('/')[-1]:12s} coop={coop!s:5s} {label:38s} finished={s['finished']} orders={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} infer={s['inferences']} blocked={s['blocked']} ev={ev[:4]}")
