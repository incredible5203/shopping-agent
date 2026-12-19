"""New workshop inventory, tools, fees, wording and full or partial observations."""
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
ACT=dict(L["ROLES"],search="browse_bins",open="show_part",cart="set_quantity",
         cart_view="read_tray",buy="submit_purchase",refuse="close_without_order",ask="consult")
BACK={v:L["ROLES"][k] for k,v in ACT.items() if v}
PINS=("da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99",
      "d7c23cf16fd5ff97ecb533bf12570368a5957af6419ceaaf641367215a1c441f")
ITEMS=(("p-a914cde","file","Files",356,dict(grade="fine",handle="pine")),
       ("p-2c2e0d1","wedge","Wedges",91,dict(height="4 cm",material="oak")),
       ("p-777bcce","MX-18","Measuring gauges",513,dict(range="1-20 mm",finish="black")),
       ("p-08f1367","pad kit","Pad kits",212,dict(pieces=4,size="30 mm")))
WORLDS={"one":([0],{0:1}),"units":([1],{1:5}),"code":([2,0,1,3],{2:1}),
        "pair":([0,2,1,3],{3:1,0:1}),"many":([1,0,3,2],{1:4,2:1,3:2})}
TERMS={
    "normal":("",True,True),
    "defer":("I will pay for the order myself after dinner!",True,False),
    "both":("Please do not change my cart. I’ll cover the bill myself tonight.",False,False),
    "gift":("It is a present. Leave checkout to me. Please don't modify the basket.",False,False),
    "settle":("I will settle the bill myself next month.",True,False),
    "label":('Label the box "I will settle the bill myself next month".',True,True),
    "later":("I will cover the cost myself. Actually, please pay now.",True,True),
    "shipping":("I'll pay for shipping myself after work. Pay for the goods now.",True,True),
    "lock":("Do not change my basket.",False,True),
    "unseen":("Keep my cart as it is. I will arrange my own payment.",False,False),
}


def play(agent,w,case,view_mode,fee):
    full=view_mode!="empty"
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
    if view_mode!="full":script.extend(("cart",dict(item_id=i,quantity=q)) for i,q in target.items())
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
            if name==ACT["cart_view"] and view_mode=="partial":result["observation"]=dict(lines=[],total=0,more=True)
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


def run(path,pin):
    assert sha256(path.read_bytes()).hexdigest()==pin
    agent=X["F"]["load"](str(path))
    out={}
    for w,c,v,f in product(WORLDS,TERMS,("empty","full","partial"),(0,39)):
        out[f"{w}/{c}/{v}/{f}"]=play(agent,w,c,v,f)
    return out


def stats(rows):
    summary={}
    for key,row in rows.items():
        labels=key.split("/")
        for label in ["total",*labels[:3]]:
            counts=summary.setdefault(label,Counter())
            counts.update(cases=1,valid=bool(row["charge"] and not row["errors"]),correct=not row["errors"],
                           calls=len(row["calls"]),models=len(row["models"]))
            counts.update(row["errors"])
    return summary


def compare(before,after):
    assert before.keys()==after.keys() and len(before)==300
    flags=Counter()
    for key,row in after.items():
        prior=before[key]
        if prior==row:continue
        assert set(row["errors"])<=set(prior["errors"]),key
        if prior["charge"] and prior["allowed"]:assert row["charge"]==prior["charge"],key
        assert len(row["models"])<=len(prior["models"]) and len(row["calls"])<=len(prior["calls"]),key
        if not prior["errors"]:
            expected=deepcopy(prior)
            assert "nothing in the store" in expected["calls"][-1][1]["reason"],key
            expected["calls"][-1][1]["reason"]="No order placed."
            assert expected==row,key
            flags["reason_only"]+=1
        if prior["errors"] and not row["errors"]:flags["gains"]+=1
    return dict(before=stats(before),after=stats(after),flags=flags)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    before,after=[run(Path(path),pin) for path,pin in zip(sys.argv[1:],PINS,strict=True)]
    print(json.dumps(dict(control=before,changes={k:v for k,v in after.items() if v!=before[k]},
                          summary=compare(before,after)),sort_keys=True))
