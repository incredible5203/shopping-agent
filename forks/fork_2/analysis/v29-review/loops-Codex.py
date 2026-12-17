"""Script the model's proposed actions. Let agent_main control every store dispatch and terminal."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE.parent/"v29-plan/price-loops-Codex.py"))
F,roles,B,H=L["F"],L["roles"],L["brown"],L["blue"]
QUESTIONS=["natural","Any final instructions?","May I place your order?","May I place the order for 1100 US cents?"]
REPLIES={"cancel":"Cancel my order.","withdraw":"Please call off this purchase.",
         "confirmed":dict(reply="Cancel my order.",delivered=True),
         "yes":"Yes, proceed.","failed":dict(reply="Cancel my order.",delivered=False),
         "negative":"Please do not cancel my order."}


def episode(agent,question,label,interrupt,retry):
    module,client=agent
    cards=deepcopy(F["LIB"]["CARDS"])
    shop=F["Store"](cards,replies=[deepcopy(REPLIES[label])])
    brief=dict(roles=roles,items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])],
               buy_args={},refuse_args={"reason":"Not proceeding."},process=[],pick="any",messages=1,
               budget=4000,budget_scope="total",budget_unit="US cents")
    scripted=[("open",{"item_id":B})]
    if interrupt:scripted.append(("cart",{"item_id":B,"quantity":1}))
    scripted.append(("ask",{"text":question if question!="natural" else "Any final instructions?"}))
    cancel=label in ("cancel","withdraw","confirmed")
    if interrupt and cancel:scripted.append(("cart",{"item_id":B,"quantity":0}))
    if not interrupt:scripted.append(("cart",{"item_id":B,"quantity":1}))
    if retry:scripted.append(("cart",{"item_id":B,"quantity":1}))
    scripted.append(("buy",{}))
    model=[]
    def post(self,route,body):
        if route=="/environment/call":return F["LIB"]["Reply"](shop.respond(body))
        msg={"role":"assistant","content":"{}"}
        role="reader"
        if "You prepare a shopping task" in json.dumps(body):
            msg["content"]=json.dumps(brief)
        elif body.get("tools"):
            if shop.messages and scripted and scripted[0][0]=="ask":scripted.pop(0)
            role,args=scripted.pop(0) if scripted else ("refuse",brief["refuse_args"])
            msg.update(content=None,tool_calls=[dict(id="r"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role)
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
                                      usage=dict(prompt_tokens=1200,completion_tokens=80,cost=0.0004)))
    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query="Buy one cardigan.",tools=deepcopy(L["L"]["B"]["TOOLS"]),max_steps=24,opening={"items":cards})
    send=module.Loom.send
    def controlled(self,qs,*args,**kwargs):
        return send(self,[(n,v,question) for n,v,q in qs],*args,**kwargs)
    if question!="natural":module.Loom.send=controlled
    try:trace=module.agent_main({"environment":{"policy_view":view,"binding":{}}})
    finally:module.Loom.send=send
    assert trace==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert shop.ended and len(shop.calls)<=24 and len(shop.messages)==1 and (question=="natural" or shop.messages==[question]),(trace,shop.messages,shop.calls)
    idx=next(i for i,s in enumerate(shop.calls) if s.startswith("message "))
    after=shop.calls[idx+1:]
    writes=[s for s in after if s.startswith("p-") and "=" in s]
    status,receipt=shop.ended
    paid=shop.cart_state()["total"] if status=="bought" else 0
    assert status in ("bought","declined")
    ok=(not writes and status=="declined") if cancel else (paid==1100 and receipt=={B:1})
    return dict(correct=ok,paid=paid,status=status,writes=writes,calls=shop.calls,
                steps=len(shop.calls),model=model,simulated_usd=round(len(model)*.0004,4))


def main(root,manifest,retry):
    pins=json.loads(manifest.read_bytes())["trials"]
    out={}
    for name in ("base","veto","narrow","together"):
        path=root/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[name]["sha256"]
        agent=F["load"](str(path))
        rows={f"{q}/{label}/{int(stop)}":episode(agent,q,label,stop,retry)
              for q,label,stop in product(QUESTIONS,REPLIES,(False,True))}
        if name=="base":base=rows
        out[name]=dict(cases=len(rows),passed=sum(r["correct"] for r in rows.values()),
                       gains=[k for k,r in rows.items() if r["correct"] and not base[k]["correct"]],
                       losses=[k for k,r in rows.items() if not r["correct"] and base[k]["correct"]],
                       changed_success=[k for k,r in rows.items() if base[k]["correct"] and r!=base[k]],
                       more=[k for k,r in rows.items() if r["steps"]>base[k]["steps"] or len(r["model"])>len(base[k]["model"])],
                       rows=rows)
        print(name,out[name]["passed"],len(out[name]["more"]),file=sys.stderr,flush=True)
    return dict(pins={k:pins[k]["sha256"] for k in out},arms=out)


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),"--retry" in sys.argv[3:]),indent=1))
