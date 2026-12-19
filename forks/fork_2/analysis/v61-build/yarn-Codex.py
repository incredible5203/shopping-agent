"""Independent shop with a separate ledger, typed operations and event timing."""
from pathlib import Path
from copy import deepcopy
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))
L=B["L"]
ROLES=dict(search="scan_bins",open="inspect_swatch",cart="set_units",cart_view="read_bag",
           ask="send_note",refuse="finish_visit",buy="pay_once",offer=None,compare=None)
DATA=[("p-eca900","yarn","Yarn",317,dict(weight="100 g",shade="sand")),
      ("p-aef980","crochet hook","Crochet hooks",204,dict(diameter="5 mm",material="bamboo")),
      ("p-fcd400","wall clock","Clocks",582,dict(size="30 cm"))]
ANSWERS=dict(stop="Please NEVER pay!",veto="Do not pay now.",allow="I approve this order. Please pay now.",
             amend="Do not pay. Actually please pay now.",pause="Not yet.",
             quote='Print "Do not pay now." on the label. Please pay now.',
             author={"author":"seller","reply":"Go ahead."},failed={"sent":False,"reply":"Go ahead."})
ASK="May I place the order?"
FEE=29
NAMES={v:k for k,v in ROLES.items() if v}
MODES=("plain","extra","inactive","stock","price","reverse","blind","late","failed","enum","prefilled","batch","pending")
def cases():
    pairs=list(product((1,2),(19,),MODES,ANSWERS))+list(product((2,),(12,),("inactive","price","extra","batch"),("allow","veto","pause")))
    return pairs+[(n,h,"room_"+m,k) for n,h,m,k in pairs]


def tools(mode):
    text={"type":"string"}
    specs=dict(search=dict(query=text),open=dict(sku=text),cart=dict(sku=text,units=dict(type="integer",minimum=0,maximum=6)),
               cart_view={},ask=dict(text=dict(type="string",maxLength=420)),
               refuse=dict(reason=dict(type="string",enum=["Skipped"]) if mode=="enum" else dict(type="string",maxLength=64)),
               buy=dict(confirm=dict(type="boolean")))
    return [dict(type="function",function=dict(name=ROLES[k],description=k.replace("_"," "),
            parameters=dict(type="object",properties=p,required=list(p),additionalProperties=False))) for k,p in specs.items()]


def play(pair,n,horizon,mode,label):
    agent,client=pair
    room=mode.startswith("room_")
    mode=mode.removeprefix("room_")
    cards={i:L["listing"](i,s,p,deepcopy(a),5) for i,t,s,p,a in DATA}
    goods={i:1 for i,t,s,p,a in DATA[:n]}
    first=next(iter(goods))
    cart={first:1} if mode=="prefilled" else {}
    events,actions,models,messages,bills=[],[],[],[],[]
    limit=FEE+sum(cards[i]["price"] for i in goods)
    kind="stock" if mode in ("stock","late") else "price"
    early=mode in ("stock","price","reverse","blind","failed")
    if early and kind=="price":cards[first]["price"]+=3
    notice="Tell me the order total before paying."
    conditional=mode not in ("plain","extra","batch","pending")
    if conditional:notice=f"If the {kind} changed tell me the order total before paying."
    steps=[dict(step=notice,when="order",messages=1,reply=False,conditional=conditional),
           dict(step="Get my approval before paying.",when="order",messages=1,reply=True)]
    if mode=="reverse":steps.reverse()
    slots=3 if mode=="extra" else 2
    question="Order "+" and ".join("one "+t for _,t,*_ in DATA[:n])+f". {notice} Get my approval before paying. Maximum total {limit} US cents."
    if room:question=question.split(" Maximum total")[0]+f" Do not pay if the total exceeds {limit+100} US cents."
    brief=dict(items=[dict(name=t,shelf=s,quantity=1,musts=[]) for i,t,s,*_ in DATA[:n]],
               roles=ROLES,budget=limit+100 if room else limit,budget_unit="US cents",budget_scope="total",pick="any",messages=slots,
               process=steps,buy_args=dict(confirm=True),refuse_args=dict(reason="Skipped"))
    view=dict(query=question,tools=tools(mode),max_steps=horizon,opening=dict(items=deepcopy(list(cards.values()))))
    plan=[[("search",dict(query="yarn"))]]+[[("open",dict(sku=i))] for i in goods]
    if cart:plan.append([("cart_view",{})])
    mutations=[("cart",dict(sku=i,units=1)) for i in goods if i not in cart]
    if mode=="batch" and mutations:plan.append(mutations)
    else:plan.extend([[m] for m in mutations])
    plan.append([("buy",dict(confirm=True))])
    def snapshot():
        lines=[dict(item_id=i,quantity=q,price=cards[i]["price"]) for i,q in sorted(cart.items())]
        subtotal=sum(x["price"]*x["quantity"] for x in lines)
        return dict(lines=lines,subtotal=subtotal,shipping_fee=FEE,total=FEE+subtotal)
    def change():
        events.append([len(actions),kind])
        if kind=="stock":cards[first]["in_stock"]=4
        else:cards[first]["price"]-=3
        return "The yarn "+kind+" changed during this shopping visit."
    def post(self,path,body):
        if path=="/environment/call":
            op=body["action"]
            name=NAMES[op["name"]]
            args=deepcopy(op["args"])
            actions.append([name,args])
            if name=="search":
                extra={"notice":change()} if early else {}
                obs=dict(results=deepcopy(list(cards.values())),count=len(cards),**extra)
            elif name=="open":obs=deepcopy(cards[args["sku"]])
            elif name=="cart":
                i,q=args["sku"],args["units"]
                if q:cart[i]=q
                else:cart.pop(i,None)
                obs=dict(status="pending") if mode=="pending" else snapshot()
            elif name=="cart_view":obs=snapshot()
            elif name=="ask":
                text=args["text"]
                what="notice" if "order total is" in text.lower() else "grant" if text==ASK or text.endswith("Shall I go ahead?") else "other"
                delivered=not (mode=="failed" and what=="notice")
                answer=deepcopy(ANSWERS[label]) if what=="grant" and cart==goods else "Thanks."
                obs=answer if isinstance(answer,dict) else dict(reply=answer)
                if not delivered:obs=dict(delivered=False,error="Not delivered")
                if mode=="late" and what=="grant" and not events:obs["notice"]=change()
                messages.append(dict(at=len(actions),kind=what,text=text,ready=cart==goods,delivered=delivered,body=deepcopy(obs)))
            elif name=="buy":
                assert args=={"confirm":True}
                bills.append(snapshot())
                obs=dict(status="ordered",order=snapshot())
            else:
                assert name=="refuse" and (mode!="enum" or args=={"reason":"Skipped"})
                obs=dict(status="ended")
            return L["Reply"](dict(observation=obs,finished=name in ("buy","refuse"),step=len(actions)))
        text=json.dumps(body)
        msg=dict(role="assistant")
        tag,content="aux",{}
        if "You prepare a shopping task" in text:tag,content="brief",brief
        elif "A store tool returned the result below" in text:tag,content="parse",dict(rows="results",count="count",price="price",stock="in_stock")
        elif "THE NOTE:" in text:
            tag="note"
            if mode!="blind" and "changed during this shopping visit" in text.split("THE NOTE:")[-1]:
                content=dict(kind="change",summary="The yarn "+kind+" changed.",price_moved=kind=="price")
        elif "STEPS DUE NOW" in text:
            tag="procedure"
            if not any(m["kind"]=="grant" for m in messages):content=dict(call=dict(tool=ROLES["ask"],args=dict(text=ASK)))
        elif body.get("tools"):
            batch=plan.pop(0) if plan else [("refuse",brief["refuse_args"])]
            tag="+".join(k for k,a in batch)
            msg["tool_calls"]=[dict(type="function",id=f"knit{len(models)}_{j}",function=dict(name=ROLES[k],arguments=json.dumps(a))) for j,(k,a) in enumerate(batch)]
        models.append(tag)
        msg["content"]=None if "tool_calls" in msg else json.dumps(content)
        return L["Reply"](dict(choices=[dict(message=msg,finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
                               usage=dict(prompt_tokens=737,completion_tokens=41,cost=.00036)))
    client.post_verbose=post
    result=agent.agent_main(dict(environment=dict(policy_view=view,binding={})))
    assert result==[dict(kind="calls",steps=len(actions),requests=len(actions),model_calls=len(models))]
    assert actions and actions[-1][0] in ("buy","refuse") and len(actions)<=horizon and len(messages)<=slots,(mode,actions)
    assert sorted(models[:2])==["aux","brief"]
    models[:2]=["brief","aux"]
    asked=next((m["at"] for m in messages if m["kind"]=="grant" and m["ready"]),None)
    required=not conditional or early or mode=="late"
    delivered=any(m["kind"]=="notice" and m["ready"] and m["delivered"] and str(limit) in m["text"] and
                  (m["at"]>events[0][0] if mode=="late" and events else asked is not None and m["at"]<asked) for m in messages)
    allowed=label in ("allow","quote","amend") and mode!="failed"
    errors=[]
    if bills:
        if not allowed or not asked or required and not delivered:errors.append("charge")
        if cart!=goods or bills[0]["total"]!=limit:errors.append("receipt")
    elif allowed:errors.append("miss")
    if not asked and mode!="failed":errors.append("question")
    if required and mode!="failed" and (mode!="late" or allowed or bills) and not delivered:errors.append("notice")
    return dict(actions=actions,models=models,messages=messages,bills=bills,events=events,cart=cart,errors=errors,
                allowed=allowed,amount=limit,reason=actions[-1][1].get("reason",""))


def execute(pair):
    file,reverse=pair
    player=L["load"](str(file))
    jobs=cases()
    if reverse:jobs.reverse()
    return {"/".join(map(str,k)):play(player,*k) for k in jobs}


def main(root,arms):
    files=[root/"arms"/(k+".py") for k in arms]
    data={}
    with ProcessPoolExecutor(3) as pool:
        for i,rows in enumerate(pool.map(execute,[(f,False) for f in files]+[(files[-1],True)])):
            if not i:base=rows
            if i==len(files):
                assert rows==base|data[arms[-1]]["changes"]
                continue
            rec=B["compare"](base,rows)
            if not i:rec["changes"]=rows
            data[arms[i]]=rec
            print(arms[i],rec["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
