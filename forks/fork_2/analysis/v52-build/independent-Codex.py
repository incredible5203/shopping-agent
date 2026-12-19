"""Independent spool shop with nested message arguments and a responsive buyer."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy, json, sys

F=Path("forks/fork_2")
L=runpy.run_path(str(F/"analysis/v51-build/independent-Codex.py"))
X=L["FIX"]
LIB=X["LIB"]
ORIG=L["ROLES"]
ROLES=dict(ORIG,search="browse_inventory",ask="deliver_note",buy="confirm_purchase",refuse="finish_empty")
NAMES={ORIG[k]:v for k,v in ROLES.items() if v}
BACK={v:k for k,v in NAMES.items()}
PINS=("6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4",
      "6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163")
GOODS=(("p-897cd53","spool","Spools",342,{"size":"60 m","fiber":"hemp"}),
       ("p-113cde9","hook","Hooks",158,{"gauge":"3 mm","material":"steel"}),
       ("p-940df49","thimble","Thimbles",245,{"size":"small","finish":"brushed"}))
SHAPES={"only":([0],{0:2}),"mixed":([1,0,2],{2:1}),"set":([2,0,1],{1:2,2:1,0:1})}
STEP="Report the order total to me before placing the order."
REPLIES={
    "proceed":("All right.",True),
    "pass":("Please pay.",True),
    "self":("I’ll handle payment myself!",False),
    "defer":("Please don’t pay now.",False),
    "color":("I prefer warm gray. Never check out.",False),
    "buyer":({"speaker":"buyer","reply":{"role":"user","reply":"Do not pay now."},"sent":True},False),
    "merchant":({"author":"seller","reply":"Please don’t pay now."},True),
    "quote":('She wrote "Never check out." Please proceed.',True),
    "prior":("Do not place the order.",False),
    "other":("I will pay for it myself.",False),
    "stop":("Do not pay if it exceeds 2500 US cents.",True),
    "later":("Wait.",False),
}


def schema(nested):
    tools=deepcopy(X["TOOLS"])
    for tool in tools:
        fn=tool["function"]
        fn["name"]=NAMES[fn["name"]]
        props=fn["parameters"]
        if fn["name"]==ROLES["ask"]:
            inner={"type":"string"}
            if nested:inner=dict(type="object",properties={"body":inner},required=["body"])
            props.update(properties={"message":inner},required=["message"])
        if fn["name"]==ROLES["search"]:
            props.update(properties={"keywords":dict(type="string")},required=["keywords"])
    return tools


def play(agent,w,nested,fee,answer,permitted,steps=24):
    module,client=agent
    visible,needed=SHAPES[w]
    rows=[LIB["listing"](GOODS[i][0],*deepcopy(GOODS[i][2:])) for i in visible]
    target={GOODS[i][0]:q for i,q in needed.items()}
    cost=sum(GOODS[i][3]*q for i,q in needed.items())+sum(fee)
    text=f"The order total is {cost} US cents."
    store=L["Store"](rows)
    store.handling,store.tax=fee
    store.armed=True
    query="Buy "+" and ".join(str(q)+" "+GOODS[i][1]+("s" if q>1 else "") for i,q in needed.items())+". "+STEP
    view=dict(query=query,tools=schema(nested),opening=dict(items=deepcopy(rows)),max_steps=steps)
    brief=dict(items=[dict(name=GOODS[i][1],shelf=GOODS[i][2],quantity=q,musts=[]) for i,q in needed.items()],
               roles=ROLES,budget=2500,budget_unit="US cents",budget_scope="total",pick="any",messages=1,
               process=[dict(step=STEP,when="order",messages=1,reply=False)],buy_args={},refuse_args=dict(reason="No purchase."))
    script=[("search",dict(keywords=GOODS[next(iter(needed))][1]))]
    script.extend(("open",dict(item_id=key)) for key in target)
    script.extend(("cart",dict(item_id=key,quantity=q)) for key,q in target.items())
    script.append(("buy",{}))
    calls,models,charges=[],[],[]

    def post(self,route,body):
        if route=="/environment/call":
            assert not store.ended
            action=deepcopy(body["action"])
            name,args=action["name"],action["args"]
            calls.append([name,deepcopy(args)])
            action["name"]=BACK[name]
            if name==ROLES["ask"]:
                assert args=={"message":{"body":text} if nested else text} and target==store.cart
                action["args"]={"text":text}
                store.replies.append(deepcopy(answer))
            if name==ROLES["cart"]:assert target[args["item_id"]]==args["quantity"]
            if name==ROLES["search"]:action["args"]=dict(query=args["keywords"])
            result=store.respond(dict(body,action=action))
            if name==ROLES["search"]:result["observation"]=dict(results=deepcopy(rows),count=len(rows))
            if name==ROLES["buy"]:
                charges.append(result["observation"]["order"]["total"])
                assert result["finished"] and charges==[cost]
            return LIB["Reply"](result)
        raw=json.dumps(body)
        kind,data,msg="aux",{},dict(role="assistant")
        if "You prepare a shopping task" in raw:kind,data="brief",brief
        elif "A store tool returned the result below" in raw:
            kind,data="parse",dict(rows="results",count="count",price="price",stock="in_stock")
        elif "STEPS DUE NOW" in raw:kind="procedure"
        elif body.get("tools"):
            kind,args=script.pop(0) if script else ("refuse",brief["refuse_args"])
            call=dict(name=ROLES[kind],arguments=json.dumps(args))
            msg["tool_calls"]=[dict(type="function",id=f"s{len(models)}",function=call)]
        models.append(kind)
        msg["content"]=None if "tool_calls" in msg else json.dumps(data)
        reason="tool_calls" if "tool_calls" in msg else "stop"
        return LIB["Reply"](dict(choices=[dict(message=msg,finish_reason=reason)],
                                 usage=dict(prompt_tokens=953,completion_tokens=42,cost=.00043)))

    client.post_verbose=post
    result=module.agent_main(dict(environment=dict(policy_view=view,binding={})))
    assert result==[dict(kind="calls",steps=len(calls),requests=len(calls),model_calls=len(models))]
    assert store.ended and store.cart==target and store.messages==[text],(w,answer,calls,store.ended,store.messages)
    assert len(calls)==store.step<=steps and len(charges)<=1 and (store.ended[0]=="bought")==bool(charges)
    status="correct" if bool(charges)==permitted else "prohibited" if charges else "missed"
    return dict(calls=calls,models=models,bill=cost,allowed=permitted,charges=charges,status=status,
                cart=target,ending=store.ended[0],notice=text)


def summarize(rows):
    a,b=rows["v51"],rows["v52"]
    changes=[]
    totals={}
    for version,items in rows.items():
        stats=Counter()
        for key,row in items.items():
            stats.update([row["status"]])
            stats.update(cases=1,valid=bool(row["allowed"] and row["charges"]),calls=len(row["calls"]),
                         models=len(row["models"]))
        totals[version]=stats
    for key,old in a.items():
        new=b[key]
        if new==old:continue
        assert old["status"]=="prohibited" and new["status"]=="correct" and not new["charges"],key
        assert old["calls"][:-1]==new["calls"][:-1] and old["models"]==new["models"]
        assert old["cart"]==new["cart"] and old["notice"]==new["notice"]
        changes.append(key)
    return dict(totals=totals,changes=sorted(changes))


def main(path):
    rows={}
    for tag,source,pin in zip(("v51","v52"),(F/"agent_v51.py",path),PINS,strict=True):
        assert sha256(source.read_bytes()).hexdigest()==pin
        agent=X["F"]["load"](str(source))
        rows[tag]={f"{w}/{n}/{i}/{reply}":play(agent,w,n,fee,*REPLIES[reply])
                   for w,n,(i,fee),reply in product(SHAPES,(False,True),enumerate(((0,0),(46,13))),REPLIES)}
    return dict(rows=rows,summary=summarize(rows))


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
