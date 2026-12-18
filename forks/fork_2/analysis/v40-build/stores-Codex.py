"""Cross the distribution, frozen source and all rollback subsets in additional simulated stores."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import sys,runpy,json

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
A=runpy.run_path(str(HERE.parent/"v39-build/stores-Codex.py"))
X,F,E,L=A["X"],A["F"],A["E"],A["L"]
ASK="Any further instructions?"
YES="Yes, go ahead."
OFFER="Should I place your order?"
GOODS=(("p-h65901","ladle","Ladles",1037),("p-h65902","bowl","Bowls",863),("p-h65903","mug","Mugs",769))
ROUTES=L["ROUTES"]


def permissions():
    tests={}
    for product,price,fee in (("tumbler",1459,63),("pitcher",1816,112)):
        due=price+fee
        both=f"Can I place one {product} in the basket and then pay for it?"
        held=f"Could I purchase the {product} already in your cart without changing your cart?"
        permit=f"Please put the {product} into my basket and check out."
        def add(key,want,q=both,a=YES,*,cap=due,existing=False,extra=()):
            order=f"Please order one {product}."
            limit=f"Do not check out if the cost exceeds {cap} US cents."
            clauses=["Leave my basket alone.",limit,"I must sign off first."]
            if product=="pitcher":clauses.reverse()
            tests[product+"/"+key]=dict(item=product,price=price,fee=fee,request=" ".join([order]+clauses),
                   held=existing,want=want,turns=[(q,a),*extra])
        add("equal","pay")
        add("fee puts it over","prepare",cap=due-1)
        add("lower price","pay",cap=due+15)
        add("reversed","pay",f"Should I pay for it after adding one {product} to your cart?","Sure.")
        add("buy in words","pay",ASK,permit)
        add("edit words","prepare",ASK,"You may prepare the cart. Do not pay.")
        add("edit then pay","pay",ASK,"You may update my basket. Do not pay.",extra=[(ASK,"Please pay now.")])
        add("pay only","block","May I check out?","Yes.")
        add("wrong quantity","block",f"Could I place two {product}s in your basket and then check out?")
        add("wrong item","block","Can I add a plate and then place your order?")
        add("unrelated assent","block","May the gift bag be pale blue?","Yes, please.")
        add("literal","block",ASK,'Engrave "'+permit+'"')
        add("decline","block",a="Please leave it alone.")
        add("seller","block",a=dict(sender="merchant",reply="Yes."))
        add("missing","block",a=dict(sent=False,reply=YES))
        add("waiver alone","block","May I waive your payment limit?","Yes.",cap=price)
        add("waiver both","pay",ASK,"I remove my payment ceiling. "+permit,cap=price)
        add("held approved","pay",held,"I approve.",existing=True)
        add("held fee","keep",held,"I approve.",existing=True,cap=due-1)
        add("held missing","keep",held,dict(delivered=False,reply="Yes."),existing=True)
        add("held wrong","keep","May I purchase the spoon already in the cart without editing it?",existing=True)
        add("held veto","keep",held,existing=True,extra=[(ASK,"Please do not check out.")])
        add("held renewed","pay",held,existing=True,extra=[(ASK,"Do not pay."),(held,"Go ahead.")])
        add("hold after grant","prepare",extra=[(ASK,"I would prefer to settle the bill myself.")])
        add("postponed","prepare",extra=[(ASK,"Wait until Monday.")])
        add("fresh stop","block",extra=[(ASK,"Do not modify the basket. Do not check out.")])
        add("later assent","prepare",extra=[(ASK,"Never pay."),("Should the bag be cotton?","I approve.")])
        add("new grant","pay",extra=[(ASK,"Do not check out."),(ASK,"You may pay now.")])
        add("undelivered veto","pay",extra=[(ASK,dict(sent=False,reply="Do not pay."))])
        add("strict after preference","prepare",extra=[(ASK,"I prefer gold."),(ASK,f"Please pay if it costs less than {due} US cents.")])
        add("inclusive revision","pay",extra=[(ASK,f"Please pay if it costs up to {due} US cents.")])
        add("above after aside","prepare",cap=due-1,extra=[(ASK,"I like pink.")])
    return tests


def exercise(agent,spec,route):
    item,fee,price=(spec[k] for k in ("item","fee","price"))
    due=price+fee
    shelf=item.title()+"s"
    sku="p-j86731" if item=="pitcher" else "p-b09351"
    class Shop(F["Store"]):
        def cart_state(self):
            view=super().cart_state()
            if view["lines"]:view.update(shipping_fee=fee,total=view["total"]+fee)
            return view
    shop=Shop([F["LIB"]["listing"](sku,shelf,price,dict(color="gold",material="ceramic"))],
              replies=[deepcopy(x) for q,x in spec["turns"]])
    ep=F["episode"](*agent,shop,[(item,shelf,1,[])],steps=17,model=lambda _: "{}",
                    cart=[(sku,1)] if spec["held"] else [])
    setup=shop.step
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=[dict(name=item,shelf=shelf,musts=[],quantity=1)],
               budget=4000,budget_unit="US cents",budget_scope="total",messages=len(spec["turns"]),process=[])
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    def state():return [ep.mandate,ep.pay_term,ep.held_grant,ep.reply_failed,ep.held_cart()]
    states=[state()]
    for q,_ in spec["turns"]:
        assert ep.send([(1,"",q)],1)
        states.append(state())
    args=dict(item_id=sku,quantity=int(not spec["held"]))
    reply=ep.act(ep.role("cart"),args)
    if reply is not None:assert ep.note_cart(ep.role("cart"),args,reply["observation"])
    states.append(state())
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and ep.step==shop.step==len(shop.calls)+setup<=17
    assert shop.messages==[q for q,_ in spec["turns"]] and not shop.replies
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    status,order=shop.ended
    receipt,cart=[{k:v for k,v in obj.items() if v} for obj in (order,shop.cart)]
    attempts=sum(c.startswith("checkout ") for c in shop.calls)
    assert attempts==int(status=="bought")==int(bool(receipt))
    amount=shop.cart_state()["total"] if receipt else 0
    faults=[]
    want=spec["want"]
    if shop.writes and (spec["held"] or want=="block"):faults.append("unauthorized edit")
    if attempts and want!="pay":faults.append("unauthorized payment")
    if want=="pay" and not receipt:faults.append("missed order")
    if attempts and (receipt!={sku:1} or amount!=due):faults.append("wrong receipt")
    if cart!=({} if want=="block" else {sku:1}):faults.append("wrong cart")
    if want in ("pay","prepare") and not spec["held"] and shop.writes!={sku:1}:faults.append("write sequence")
    return dict(errors=faults,history=states,public=dict(calls=shop.calls,messages=shop.messages,
           steps=shop.step-setup,writes=shop.writes,amount=amount,cart=cart,receipt=receipt,end=status,
           models=len(ep.model_rows),cost=round(ep.cost,7)))


def wrapping():
    rows={}
    for order in ("1","20","02","210"):
        request="Buy "+" and ".join("one "+GOODS[int(i)][1] for i in order)+"."
        due=sum(GOODS[int(i)][3] for i in order)+111
        for fabric in ("organza","jute","burlap","lace","cotton","hemp"):
            pack=f"Could your outer wrapper be {fabric}?"
            for key,allow,turns in (
                 ("retain",False,[(pack,"Yes, that's fine.")]),
                 ("missing",False,[(pack,dict(delivered=False,reply="Yes."))]),
                 ("reopen",True,[(pack,"Yes."),(OFFER,"Yes.")]),
                 ("billing",True,[(f"Should your card be billed for the {fabric}?","Yes.")])):
                rows[order+"/"+fabric+"/"+key]=dict(order=order,request=request+" Wait for my approval.",
                             budget=5800,due=due,fee=111,delta=0,dialogue=turns,pay=allow)
    return rows


def selections():
    data={}
    for field,pair in (("color",("soft muted lake green","warm bright sky blue")),
                       ("material",("polished redwood","oiled maple")),
                       ("finish",("satin ebony veneer","brushed sycamore"))):
        for phrase in ("I would prefer to pay myself.","I would rather handle payment myself.",
                       "I will settle the bill myself.","I can pay the bill myself."):
            for name,extra,pay in (
                 ("direct",[(OFFER,phrase)],False),("after reopening",[(OFFER,phrase),(ASK,"You may pay now.")],True),
                 ("seller",[(OFFER,dict(sender="merchant",reply=phrase))],True),
                 ("quoted",[(ASK,'Write "'+phrase+'"')],True),
                 ("delivery",[(ASK,dict(reply=phrase,delivered=False))],True)):
                data[field+"/"+phrase+"/"+name]=dict(field=field,values=pair,prior="",edit=True,pay=pay,extra=extra)
    return data


def events():
    stop="Do not edit my cart. Do not pay."
    cancel="Please call off the purchase."
    out={word:([stop,cancel,word],False,False) for word in (
         "Give me a moment!", "Let me think about it.", "Let me consider it.", "I need more time.", "I am still deciding.")}
    out.update(renew=([stop,cancel,"You may change the basket and pay now."],True,True),
               held=([stop,"You may pay for the current item now. Leave my cart alone."],False,True),
               undelivered=([stop,cancel,dict(sent=False,reply="You may edit my cart and pay now.")],False,False))
    return out


def public():
    cases={}
    for mode in ("required","optional"):
        for color in ("rust red","smoke grey","pale mint green"):
            pref="I want "+color+"."
            grant=pref+" Please change the basket and place my order now."
            for name,a,want,cap in (
                 ("approve",grant,"buy",1853),("lower",grant,"prepare",1852),
                 ("edit only",pref+" You may edit my basket. Do not pay.","prepare",1853),
                 ("choice",pref,"stop",1853),("pay only",pref+" You may pay now.","stop",1853),
                 ("literal",pref+' Write "You may edit my basket and pay now."',"stop",1853),
                 ("delivery",dict(reply=grant,delivered=True),"buy",1853),
                 ("failed",dict(reply=grant,delivered=False),"stop",1853),
                 ("indirect",dict(sender="merchant",reply=grant),"stop",1853),
                 ("stop","Please cancel my order.","stop",1853)):
                query=f"Buy one teapot. Wait for my approval. Leave the basket alone. Do not check out if the total exceeds {cap} US cents."
                cases[mode+"-"+name+"/"+color]=dict(color=color,answer=a,want=want,query=query)
    return cases


def entry(agent):
    one,two="p-p80001","p-p80004"
    E["fresh"].__globals__.update(ONE=one,TWO=two,PRICE={one:1742,two:1574},FEE=111)
    module=agent[0]
    start=module.agent_main
    def bounded(inp):
        inp["environment"]["policy_view"]["max_steps"]=12
        return start(inp)
    try:
        module.agent_main=bounded
        data={mode:{k:L["public"](agent,k,r) for k,r in inputs["entry"].items() if k.startswith(mode)}
              for mode in ("required","optional")}
        assert all(len(r["public"]["calls"])<=12 for rows in data.values() for r in rows.values())
        return data
    finally:module.agent_main=start


def run(path):
    if path.stem in ("rqev","u39"):
        actual=FORK/("dist/agent.py" if path.stem=="rqev" else "agent_v39.py")
        assert actual.read_bytes()==path.read_bytes()
        path=actual
    agent=F["load"](str(path))
    L["craft"].__globals__["ITEMS"]=GOODS
    groups=dict(
        permission={f"{k}/{r}":exercise(agent,s,r) for k,s in inputs["permission"].items() for r in ROUTES},
        wrapping={f"{k}/{r}/{last}":L["craft"](agent,s,r,last)
                  for k,s in inputs["wrapping"].items() for r in ROUTES for last in (False,True)},
        events={f"{k}/{t}/{r}/{swap}":A["event"](agent,s,t,r,swap)
                for k,s in inputs["events"].items() for t in ("price","stock") for r in ROUTES for swap in (False,True)},
        owners={k+"/"+r:A["choose"](agent,s,r) for k,s in inputs["owners"].items() for r in ROUTES},
        **entry(agent))
    print(path.stem,[(k,sum(not x["errors"] for x in v.values()),len(v)) for k,v in groups.items()],
          file=sys.stderr,flush=True)
    return json.loads(json.dumps(groups))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,manifest=map(Path,sys.argv[1:])
    pins=json.loads(manifest.read_bytes())["trials"]
    paths=[root/(k+".py") for k in pins if k!="base"]
    assert paths[0].stem=="u39" and paths[-1].stem=="rqev"
    assert all(sha256(p.read_bytes()).hexdigest()==pins[p.stem]["sha256"] for p in paths)
    inputs=dict(permission=permissions(),wrapping=wrapping(),events=events(),owners=selections(),entry=public())
    print(json.dumps(dict(inputs=inputs,**X["compare"](paths,run)),indent=1))
