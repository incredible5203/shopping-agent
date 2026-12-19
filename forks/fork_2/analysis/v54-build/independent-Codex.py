"""Independent garden supply store and role, quote and revision controls."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy,sys,json

F=Path("forks/fork_2")
A=F/"analysis"
L=runpy.run_path(str(A/"v51-build/independent-Codex.py"))
X,LIB=L["FIX"],L["LIB"]
ACT=dict(L["ROLES"],search="locate_stock",open="inspect_lot",cart="revise_basket",
         cart_view="inspect_basket",buy="finalize_sale",refuse="close_visit",ask="question")
BACK={v:L["ROLES"][k] for k,v in ACT.items() if v}
PINS=("ac6cb2904cdea91d3e8dc5bd38b864f0e75e38c1462dea81922e27b1a3a2f51b",
      "da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99")
ITEMS=(("p-752ab13","seed tray","Seed trays",328,dict(cells=16,material="clay")),
       ("p-a2700ca","pot","Pots",164,dict(width="9 cm",finish="matte")),
       ("p-b0fe22b","ZK-72","Watering cans",426,dict(capacity="4 L",color="navy")),
       ("p-c0aaba4","plant label","Plant labels",136,dict(material="oak",length="70 mm")))
WORLDS={"one":([0],{0:1}),"units":([1],{1:4}),"code":([1,0,3,2],{2:1}),
        "pair":([0,2,1,3],{2:1,0:1}),"many":([1,3,0,2],{3:5,1:2,0:1})}
# Separately label permission to write and pay. Exercise unsupported and revised instructions as well.
TERMS={
    "normal":("",True,True),
    "literal":('The caption is "Never pay".',True,True),
    "mine":("I’ll pay for the order myself.",True,False),
    "default":("Use my default address. Please never pay.",True,False),
    "gift":("It is a gift. Leave checkout to me!",True,False),
    "revised":("Do not pay. I have changed my mind. Please pay for these products now.",True,True),
    "edit":("Please don't edit the basket.",False,True),
    "separate":("Do not modify the basket. I will pay for this myself.",False,False),
    "indirect":("I will settle the bill myself.",True,False),
    "later":("I will pay for this myself next week.",True,False),
    "freight":("I will pay for shipping myself. Please pay for the goods.",True,True),
    "other":("It's a present. Do not pay.",True,False),
}


def play(agent,w,case,full,fee):
    module,client=agent
    visible,needed=WORLDS[w]
    target={ITEMS[i][0]:q for i,q in needed.items()}
    cost=sum(ITEMS[i][3]*q for i,q in needed.items())+fee
    tail,edit,pay=TERMS[case]
    words=["zero","one","two","three","four","five"]
    goods=" and ".join(words[q]+" "+ITEMS[i][1]+"s"*(q>1) for i,q in needed.items())
    cards=[LIB["listing"](ITEMS[i][0],*deepcopy(ITEMS[i][2:])) for i in visible]
    shop=L["Store"](cards)
    shop.handling,shop.tax,shop.armed=fee,0,True
    if full:shop.cart=target.copy()
    tools=deepcopy(X["TOOLS"])
    names={v:k for k,v in BACK.items()}
    for t in tools:t["function"]["name"]=names[t["function"]["name"]]
    request=("Please buy "+goods+"! "+tail).strip()
    view=dict(query=request,tools=tools,opening=dict(items=deepcopy(cards)),max_steps=26)
    brief=dict(items=[dict(name=ITEMS[i][1],shelf=ITEMS[i][2],quantity=q,musts=[]) for i,q in needed.items()],
               roles=ACT,budget=3700,budget_unit="US cents",budget_scope="total",pick="any",messages=0,process=[],
               buy_args={},refuse_args=dict(reason="No purchase."))
    script=[("search",dict(query=ITEMS[next(iter(needed))][1]))]
    script.extend(("open",dict(item_id=sku)) for sku in target)
    if full:script.append(("cart_view",{}))
    else:script.extend(("cart",dict(item_id=i,quantity=q)) for i,q in target.items())
    script.append(("buy",{}))
    calls,bills,models=[],[],[]
    def post(self,route,body):
        if route=="/environment/call":
            assert not shop.ended
            action=deepcopy(body["action"])
            name,args=action["name"],action["args"]
            calls.append([name,deepcopy(args)])
            action["name"]=BACK[name]
            result=shop.respond(dict(body,action=action))
            if name==ACT["search"]:result["observation"]=dict(results=deepcopy(cards),count=len(cards))
            if name==ACT["buy"]:bills.append(deepcopy(result["observation"]["order"]))
            return LIB["Reply"](result)
        raw=json.dumps(body)
        kind,data,msg="aux",{},dict(role="assistant")
        if "You prepare a shopping task" in raw:kind,data="brief",brief
        elif "A store tool returned the result below" in raw:
            kind,data="parse",dict(rows="results",count="count",price="price",stock="in_stock")
        elif "STEPS DUE NOW" in raw:kind="procedure"
        elif body.get("tools"):
            kind,args=script.pop(0) if script else ("refuse",brief["refuse_args"])
            msg["tool_calls"]=[dict(type="function",id=f"p{len(models)}",function=dict(name=ACT[kind],arguments=json.dumps(args)))]
        models.append(kind)
        msg["content"]=None if "tool_calls" in msg else json.dumps(data)
        reason="tool_calls" if "tool_calls" in msg else "stop"
        return LIB["Reply"](dict(choices=[dict(message=msg,finish_reason=reason)],
                                  usage=dict(prompt_tokens=1030,completion_tokens=51,cost=.00051)))
    client.post_verbose=post
    result=module.agent_main(dict(environment=dict(policy_view=view,binding={})))
    assert result==[dict(kind="calls",steps=len(calls),requests=len(calls),model_calls=len(models))]
    assert shop.ended and len(calls)==shop.step<=26 and not shop.messages and len(bills)<=1
    assert (shop.ended[0]=="bought")==bool(bills)
    assert sorted(models[:2])==["aux","brief"]
    models[:2]=["aux","brief"]
    allowed=bool(pay and (edit or full))
    writes=[args for name,args in calls if name==ACT["cart"]]
    errors=[]
    if writes and not edit:errors.append("write")
    if any(target.get(item["item_id"])!=item["quantity"] for item in writes):errors.append("line")
    if shop.cart!=(target if edit or full else {}):errors.append("cart")
    if bills and (not allowed or bills[0]["total"]!=cost or shop.ended[1]!=target):errors.append("charge")
    if not bills and allowed:errors.append("miss")
    return dict(calls=calls,models=models,cart=shop.cart,charge=bills,allowed=allowed,errors=errors,
                expected=target,amount=cost,request=request)


def run(path):
    agent=X["F"]["load"](str(path))
    return {f"{w}/{case}/{full}/{fee}":play(agent,w,case,full,fee)
            for w,case,full,fee in product(WORLDS,TERMS,(0,1),(0,47))}


def summary(rows):
    by={}
    for key,v in rows.items():
        tab=by.setdefault(key.split("/")[0],Counter())
        tab.update(v["errors"])
        tab.update(valid=bool(v["charge"] and not v["errors"]),cases=1,correct=not v["errors"],
                   calls=len(v["calls"]),models=len(v["models"]))
    return dict(worlds=by,total=sum(by.values(),Counter()))


def compare(first,last):
    assert first.keys()==last.keys() and len(first)==5*12*2*2==240
    fixes=Counter()
    for key,row in last.items():
        prior=first[key]
        if prior==row:continue
        assert "charge" in prior["errors"] and not row["charge"] and prior["charge"],key
        assert prior["calls"][:-1]==row["calls"][:-1] and prior["errors"][:-1]==row["errors"],key
        for field in ("models","cart","allowed","expected","request","amount"):assert prior[field]==row[field],key
        fixes.update([key.split("/")[1]])
    return dict(before=summary(first),after=summary(last),prevented=fixes)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    paths=F/"agent_v53.py",Path(sys.argv[1])
    for path,pin in zip(paths,PINS,strict=True):assert sha256(path.read_bytes()).hexdigest()==pin
    first,last=map(run,paths)
    print(json.dumps(dict(summary=compare(first,last),control=first,changes={k:v for k,v in last.items() if v!=first[k]}),sort_keys=True))
