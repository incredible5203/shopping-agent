"""Exercise all four changed code objects through agent_main. No agent methods replaced."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,sys,runpy
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"structure-Codex.py"))
Y=HERE.parent/"v30-plan"
L=runpy.run_path(str(Y.parent/"v29-review/loops-Codex.py"))
F,roles,B=L["F"],L["roles"],"p-c00002"

def test(agent,mode,installed):
    module,client=agent
    cards=deepcopy(F["LIB"]["CARDS"])
    items=[dict(name="cardigan",shelf="Cardigans",quantity=1,musts=[])]
    duty="Ask me which color I prefer for the cardigan."
    query="Buy one cardigan. "+duty
    if mode=="multi":
        cards.append(F["LIB"]["listing"]("p-h00001","Hoodies",901,{"color":"green","material":"cotton"}))
        items.append(dict(name="hoodie",shelf="Hoodies",quantity=1,musts=[]))
        query="Buy one cardigan and one hoodie. "+duty
    if mode=="empty":
        query="Buy one silk cardigan. "+duty
        items[0]["musts"]=["material: silk"]
    authority=mode in ("prepare","buy")
    process=[dict(when="choose",step=duty,messages=1)]
    if authority:
        process=[]
        query="Put one cardigan in my basket only." if mode=="prepare" else "Buy one cardigan."
    reply="No changes." if authority else "Brown please."
    shop=F["Store"](cards,replies=[reply])
    brief=dict(roles=roles,items=items,buy_args={},refuse_args={"reason":"Not proceeding."},process=process,
               pick="any",messages=1,budget=4000,budget_scope="total",budget_unit="US cents")
    scripted=[("open",{"item_id":B})]
    if not authority:scripted.insert(0,("search",{"query":"cardigan"}))
    if authority:scripted.append(("ask",{"text":"Any final instructions?"}))
    scripted.extend([("cart",{"item_id":B,"quantity":1})]*2)
    if mode=="multi":scripted.extend([("open",{"item_id":"p-h00001"}),("cart",{"item_id":"p-h00001","quantity":1})])
    scripted.append(("buy",{}))
    model=[]
    def post(self,route,body):
        if route=="/environment/call":
            response=shop.respond(body)
            if body["action"]["name"]==roles["search"]:
                response["observation"]={"results":deepcopy(cards),"count":len(cards)}
            return F["LIB"]["Reply"](response)
        msg={"role":"assistant","content":"{}"}
        role="reader"
        if "You prepare a shopping task" in json.dumps(body):
            msg["content"]=json.dumps(brief)
        elif "A store tool returned the result below" in json.dumps(body):
            msg["content"]=json.dumps(dict(rows="results",count="count",price="price",stock="in_stock"))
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
    view=dict(query=query,tools=deepcopy(L["L"]["L"]["B"]["TOOLS"]),max_steps=24,opening={"items":cards})
    hits=Counter()
    chains={}
    def watch(frame,event,arg):
        name=frame.f_code.co_qualname
        if not (name.startswith("Interview.offer_choices") or name=="Interview.note_reply"):return
        line=frame.f_lineno
        target=None
        if event=="line":
            if line==8636:target="restricted reply"
            if line==7909 and len(frame.f_locals["self"].items)>1:target="multiple owners"
            if line==7933 and frame.f_locals["tokens"] is None:target="single owner"
            if line==7938:target="field selection"
            if line==7942 and name.endswith(".<genexpr>"):target="topic generator"
            if line==7947 and name.endswith(".rank"):target="field rank"
        if event=="return" and line==7932 and arg is False:target="empty pool"
        if target:
            hits[target]+=1
            if target not in chains:
                path=[]
                cursor=frame
                while cursor is not None:
                    path.append(cursor.f_code.co_qualname)
                    if cursor.f_code is module.agent_main.__code__:break
                    cursor=cursor.f_back
                assert cursor is not None
                chains[target]=path[::-1]
        return watch
    old=sys.gettrace()
    try:
        if installed:sys.settrace(watch)
        out=module.agent_main({"environment":{"policy_view":view,"binding":{}}})
    finally:
        sys.settrace(old)
    assert shop.ended and len(shop.calls)<=24 and len(shop.messages)<=1
    assert out==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    status,receipt=shop.ended
    result=dict(calls=shop.calls,contacts=shop.messages,cart=shop.cart,receipt=receipt,status=status,
                charged=shop.cart_state()["total"] if status=="bought" else 0,
                steps=len(shop.calls),model=model,simulated_usd=round(len(model)*.0004,4))
    return dict(result=result,hits=hits,chains=chains)


def main():
    S["installed"]()
    cases=("buy","prepare","single","multi","empty")
    arms={}
    for name,file in (("v29","agent_v29.py"),("installed","dist/agent.py")):
        agent=F["load"](str(S["FORK"]/file))
        arms[name]={k:test(agent,k,name=="installed") for k in cases}
    before,after=arms.values()
    for k in cases:
        row=after[k]["result"]
        prior=before[k]["result"]
        if k=="prepare":
            assert prior["charged"]==1100 and row["charged"]==0 and row["status"]=="declined"
            assert row["cart"]==prior["cart"]=={B:1} and not row["receipt"]
            assert prior["calls"][:-1]==row["calls"][:-1] and row["calls"][-1]=="end_without_buying"
            assert row["model"]==prior["model"] and row["contacts"]==prior["contacts"]
            assert after[k]["hits"]["restricted reply"]==1
        else:
            assert prior==row,(k,prior,row)
        if k in ("buy","single","multi"):
            expected={B:1}
            if k=="multi":expected["p-h00001"]=1
            assert row["status"]=="bought" and row["receipt"]==expected==row["cart"]
            assert row["charged"]==(2001 if k=="multi" else 1100)
        if k in ("single","multi"):
            assert len(row["contacts"])==1 and "color" in row["contacts"][0]
            assert all(after[k]["hits"][label]>0 for label in ("field selection","topic generator","field rank"))
        if k=="empty":
            assert not row["cart"] and not row["contacts"] and not row["charged"] and row["status"]=="declined"
            assert after[k]["hits"]["empty pool"]>0
    assert after["single"]["hits"]["single owner"] and after["multi"]["hits"]["multiple owners"]
    return dict(control=S["PIN"],installed=S["FINAL"],arms=arms)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
