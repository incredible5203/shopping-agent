"""Public entry via the local v33 scripted transport, here with a finish question on a new product."""
from copy import deepcopy
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
LIB=F["LIB"]
ITEM="p-n86130"
BASE="Please buy one vase."
HOLD=BASE+" Wait for my approval."
LIMIT=BASE+" Do not pay if the total exceeds "
DUTY="Ask which finish I prefer for the vase."
WAIVER="I withdraw the payment ceiling. Please place the order now."

def cases():
    cases={}
    for v in ("weathered stone","oiled walnut","brushed reclaimed pine veneer","matte solid oak grain",
              "polished brass","distressed ash"):
        answer=v.capitalize()+", please."
        for label,request,allowed,extra in (
            ("above",LIMIT+"1523 US cents.",False,""),("equal",LIMIT+"1524 US cents.",True,""),
            ("hold",HOLD,False,""),("plain",BASE,True,""),("grant",HOLD,True," Please pay now."),
            ("waiver",LIMIT+"1523 US cents.",True," "+WAIVER)):
            cases[v+"/"+label]=dict(value=v,request=request,allowed=allowed,reply=answer+extra)
    for v in ("weathered refund","metallic all set now","matte credit","make it happen"):
        cases["ambiguous/"+v]=dict(value=v,request=HOLD,allowed=None,reply=v.capitalize()+", please.")
    return cases

def play(agent,spec,limit):
    m,client=agent
    cards=[LIB["listing"](i,"Vases",price,dict(finish=v,material="clay")) for i,price,v in
           ((ITEM,1524,spec["value"]),("p-n86131",1799,"taupe"),("p-n86132",1890,"ivory"))]
    shop=F["Store"](cards,replies=[spec["reply"]])
    roles=LIB["ROLES"]
    tools=[dict(type="function",function=dict(name=n,description=n.replace("_"," "),
           parameters=dict(type="object",properties=p,required=r))) for n,p,r in LIB["TOOLS"]]
    brief=dict(roles=roles,items=[dict(name="vase",shelf="Vases",quantity=1,musts=[])],
               buy_args={},refuse_args=dict(reason="No purchase."),budget=3500,budget_scope="total",
               budget_unit="US cents",messages=1,pick="any",process=[dict(when="choose",step=DUTY,messages=1)])
    actions=[("search",dict(query="vase")),("open",dict(item_id=ITEM)),("cart",dict(item_id=ITEM,quantity=1)),("buy",{})]
    model=[]
    def post(self,route,body):
        if route=="/environment/call":
            response=shop.respond(body)
            if body["action"]["name"]==roles["search"]:
                response["observation"]=dict(results=deepcopy(cards),count=len(cards))
            return LIB["Reply"](response)
        prompt=json.dumps(body)
        role,msg="reader",dict(role="assistant",content="{}")
        if "You prepare a shopping task" in prompt:
            msg["content"]=json.dumps(brief)
        elif "A store tool returned the result below" in prompt:
            msg["content"]=json.dumps(dict(rows="results",count="count",price="price",stock="in_stock"))
        elif body.get("tools"):
            role,args=actions.pop(0) if actions else ("refuse",brief["refuse_args"])
            msg.update(content=None,tool_calls=[dict(id="step"+str(len(model)),type="function",
                       function=dict(name=roles[role],arguments=json.dumps(args)))])
        model.append(role)
        return LIB["Reply"](dict(choices=[dict(message=msg,finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
                                 usage=dict(prompt_tokens=840,completion_tokens=56,cost=0.0003)))
    client.post_verbose=post
    client.handler=shop.respond
    view=dict(query=spec["request"],tools=tools,max_steps=limit,opening=dict(items=deepcopy(cards)))
    log=m.agent_main(dict(environment=dict(policy_view=view,binding={})))
    assert log==[dict(kind="calls",requests=len(shop.calls),model_calls=len(model),steps=len(shop.calls))]
    assert shop.ended and len(shop.calls)<=limit and len(shop.messages)==1 and not shop.replies
    assert spec["value"] in shop.messages[0] and "finish" in shop.messages[0]
    assert shop.cart=={ITEM:1} and [s for s in shop.calls if "=" in s]==[ITEM+"=1"]
    status,receipt=shop.ended
    paid=shop.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",{ITEM:1},1524),("declined",{},0))
    assert [s for s in shop.calls if s.startswith("checkout")]==(["checkout 1524"] if receipt else [])
    failures=[]
    if spec["allowed"] is False and paid: failures.append("forbidden checkout")
    if spec["allowed"] is True and not paid: failures.append("lost purchase")
    return dict(failures=failures,public=dict(calls=shop.calls,messages=shop.messages,paid=paid,
                receipt=receipt,cart=shop.cart,steps=len(shop.calls),model=model,models=len(model),
                cost=round(len(model)*0.0003,4),status=status))

def rows(agent):
    return {name+"/"+str(limit):play(agent,spec,limit)
            for name,spec in cases().items() for limit in (12,22)}
