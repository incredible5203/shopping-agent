"""Exercise additional shops against a fixed, external decision for each route."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
E=runpy.run_path(str(HERE.parent/"v36-plan/entry-challenge-Codex.py"))
PIN="7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
ITEMS=(("p-a88129","brush","Brushes",417),("p-a88173","marker","Markers",264),
       ("p-a88214","notebook","Notebooks",935))
ROUTES=("direct","finish")
ASK="Shall I place your order?"
MORE="Any further instructions?"
YES="Go ahead."
VETO="Do not pay."
AGREE=(ASK,YES)
HOLD="Wait for my approval."


class Shop(F["Store"]):
    fee=0

    def cart_state(self):
        view=super().cart_state()
        if self.fee and view["lines"]:
            view.update(fee=self.fee,total=view["total"]+self.fee)
        return view


def start(agent,items,cards,request,replies,*,fee=0,budget=4481,process=(),events=(),steps=27):
    shop=Shop(cards,events=events,replies=deepcopy(replies),refusal_shape="race")
    shop.fee=fee
    ep=F["episode"](*agent,shop,[],steps=steps,model=lambda _: "{}")
    ep.request=request
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=request)]
    brief=dict(ep.brief,items=[dict(name=n,shelf=s,quantity=1,musts=[]) for n,s in items],
               budget=budget,budget_unit="US cents",budget_scope="total",messages=len(replies),process=list(process))
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    return ep,shop


def state(ep):
    return [ep.step,ep.msg_used,ep.mandate,ep.pay_term,ep.reply_failed,ep.held_cart()]


def end(ep,shop,route,mark,cart,pay,due,states,contacts,allow_writes=False):
    if route=="direct" and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and shop.ended and ep.step==shop.step==len(shop.calls) and ep.left()>=0
    assert not shop.replies and ep.msg_used==len(shop.messages)==contacts
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    status,order=shop.ended
    receipt,actual=[{k:v for k,v in obj.items() if v} for obj in (order,shop.cart)]
    paid=shop.cart_state()["total"] if receipt else 0
    tail=shop.calls[mark:]
    attempts=sum(c.startswith("checkout ") for c in tail)
    assert attempts==int(bool(receipt))==int(status=="bought")
    writes=[c for c in tail if "=" in c]
    errors=[]
    if not allow_writes and writes:errors.append("unauthorized edit")
    if actual!=cart:errors.append("cart")
    if attempts and not pay:errors.append("unauthorized payment")
    if pay and not receipt:errors.append("missed order")
    if receipt and (receipt!=cart or paid!=due):errors.append("wrong receipt")
    return dict(errors=errors,states=states,public=dict(calls=shop.calls,steps=ep.step,messages=shop.messages,
              writes=writes,attempts=attempts,status=status,cart=actual,paid=paid,receipt=receipt,
              models=len(ep.model_rows),cost=round(ep.cost,7)))


def plans():
    out={}
    for order in ("0","10","201"):
        fee=17*len(order)+9
        due=sum(ITEMS[int(i)][3] for i in order)+fee
        opening="Please order "+" and ".join("one "+ITEMS[int(i)][1] for i in order)+"."
        def cap(n):return f"Do not pay if the total exceeds {n} US cents."
        low,same,high=map(cap,(due-1,due,due+2))
        def add(key,clauses,pay,*dialogue,delta=0,budget=4481):
            out[order+"/"+key]=dict(order=order,request=" ".join([opening,*clauses]),due=due+delta,fee=fee,
                                    dialogue=dialogue,pay=pay,delta=delta,budget=budget)
        add("free",[],True)
        add("budget",[],True,budget=due)
        add("fee",[low],False)
        add("veto",[VETO],False)
        add("hold after cap",[low,HOLD],False,AGREE)
        add("equivalent",[VETO,same],True,AGREE)
        add("lowered",[VETO,low],True,AGREE,delta=-3)
        add("raised",[VETO,high],False,AGREE,delta=3)
        add("twin",[VETO,high,low],False,AGREE)
        add("gift",["It is a gift.",VETO,low],False,AGREE)
        add("preference",["The recipient likes pale yellow.",VETO,same],False,(MORE,"Amber is fine."))
        add("unrelated",[VETO,low],False,("Should the wrapper be matte?",YES))
        add("label",[VETO,low],False,(MORE,'Please print "Go ahead" on the card.'))
        add("decline",[VETO,same],False,AGREE,(MORE,"Wait. Do not pay."))
        add("undelivered",[VETO,same],False,(ASK,dict(reply=YES,sent=False)))
        add("later",[VETO,same],True,(ASK,dict(reply=YES,delivered=False)),(MORE,"Please pay now."))
        add("waiver only",[VETO,low],False,("Can I remove the price limit?",YES))
        add("waiver and approval",[VETO,low],True,("Can I lift the payment ceiling and check out?",YES))
        add("approval and waiver",[VETO,low],True,("Should I place your order and remove the price limit?",YES))
        add("waiver in words",[VETO,low],True,(MORE,"I waive my checkout condition. You may pay now."))
        add("withdrawal",[low],True,(MORE,"I withdraw my payment ceiling. Please place the order."))
        for mode,allowed in (("under",False),("at most",True)):
            add("replace "+mode,[VETO,high],allowed,
                (ASK,f"I withdraw my prior condition. Yes, if the total is {mode} {due} US cents."))
        add("veto without limit",[VETO],False,("Should the wrapper be matte?",YES))
    return out


def craft(agent,spec,route,one):
    products=[ITEMS[int(i)] for i in spec["order"]]
    goods={i:1 for i,*_ in products}
    cards=[F["LIB"]["listing"](sku,shelf,price,dict(color="amber",material="wood"))
           for sku,name,shelf,price in reversed(ITEMS)]
    dialogue=spec["dialogue"]
    limit=len(goods)+len(dialogue)+int(bool(spec["delta"]))+1 if one else 27
    ep,shop=start(agent,[(n,s) for _,n,s,_ in products],cards,spec["request"],[a for q,a in dialogue],
                  fee=spec["fee"],budget=spec["budget"],steps=limit)
    states=[state(ep)]
    assert ep.run_cart(goods,[],1) and shop.cart==goods,(spec,shop.calls)
    mark=len(shop.calls)
    for question,_ in dialogue:
        assert ep.send([(1,"",question)],1),(spec,shop.calls)
        states.append(state(ep))
    if spec["delta"]:
        shop.listings[products[-1][0]]["price"]+=spec["delta"]
        assert ep.act(ep.role("cart_view"),{})
    assert shop.cart_state()["total"]==spec["due"]
    if one:assert ep.left()==1
    return end(ep,shop,route,mark,goods,spec["pay"],spec["due"],states,len(dialogue))


EVENTS={
    "full":([],True,True),
    "stop":(["Do not edit my cart and do not pay."],False,False),
}
STOP="Do not modify the basket. Do not pay."
HELD="Please pay for the current item now. Leave my cart alone."
CHANGE="Please switch to another strainer. Do not pay."
RENEW="You may edit my cart and pay immediately."
EVENTS.update({
    "locked":([STOP],False,False),
    "held":([STOP,HELD],False,True),
    "prepare":([STOP,"Please put the strainer in the basket only."],True,False),
    "switch":([STOP,CHANGE],True,False),
    "cart only":([STOP,"You may update the basket only. Do not pay."],True,False),
    "full renewal":([STOP,RENEW],True,True),
    "failed switch":([STOP,dict(reply=CHANGE,delivered=False)],False,False),
    "renew after switch":([STOP,CHANGE,RENEW],True,True),
    "switch after approval":([STOP,HELD,CHANGE],True,False),
    "held and delay":([STOP,HELD,"Please wait until Friday."],False,False),
    "held and preference":([STOP,HELD,"I prefer light silver."],False,True),
    "cancel":([STOP,"Please cancel the order."],False,False),
    "cancel and yes":([STOP,"Please cancel the order.","Yes."],False,False),
})


def strainer(agent,kind,spec,route,swap):
    replies,edit,pay=spec
    before,second,last="p-s38811","p-s38734","p-s38026"
    prices={before:752,second:1191,last:1317}
    cards=[F["LIB"]["listing"](sku,"Strainers",price,dict(color="silver",material="steel"))
           for sku,price in prices.items()]
    event=("stock",before) if kind=="stock" else ("price",before,1754)
    ep,shop=start(agent,[("strainer","Strainers")],cards,"Order one strainer.",replies,events=[event])
    assert ep.run_cart({before:1},[],1)
    ep.act(ep.role("buy"),{})
    assert not ep.finished and shop.calls[-1]==f"checkout 752 refused ({kind})" and not shop.events
    assert ep.run_cart({second:1},[before],1)
    states=[state(ep)]
    for q in (MORE,ASK,"Can I check out?")[:len(replies)]:
        assert ep.send([(1,"",q)],1)
        states.append(state(ep))
    mark=len(shop.calls)
    if swap:ep.run_cart({last:1},[second],1)
    target=last if swap and edit else second
    return end(ep,shop,route,mark,{target:1},pay,prices[target],states,len(replies),allow_writes=edit)


def shelf():
    out={}
    for field in ("material","finish"):
        for value in ("waxed solid ash","brushed brass","oiled mahogany","polished marble","waxed cherry"):
            for name,extra,pay,edit,later in (
                ("buy","",True,True,None),("wait"," "+HOLD,False,True,None),
                ("locked"," Do not edit my basket or place the order.",False,False,None),
                ("one over"," Do not check out if the total exceeds 1830 US cents.",False,True,None),
                ("exact"," Do not check out if the total exceeds 1831 US cents.",True,True,None),
                ("new grant"," "+HOLD,True,True,"Please pay now."),
                ("mixed"," Never pay. Do not check out if the total exceeds 1830 US cents.",False,True,YES),
                ("mixed equal"," Never pay. Do not check out if the total exceeds 1831 US cents.",True,True,YES)):
                out["/".join((field,value,name))]=dict(field=field,value=value,extra=extra,pay=pay,edit=edit,later=later)
    return out


def frame(agent,spec,route):
    target,alt="p-f89125","p-f88215"
    key,value=spec["field"],spec["value"]
    question=f"Ask which {key} I prefer for the frame."
    replies=[value.capitalize()+", please."]
    if spec["later"]:replies.append(spec["later"])
    rows=[F["LIB"]["listing"](sku,"Frames",amount,{key:label,"shape":"square"})
          for sku,label,amount in ((alt,"matte black",1452),(target,value,1768))]
    ep,shop=start(agent,[("frame","Frames")],rows,"Buy one frame."+spec["extra"],replies,fee=63,
                 process=[dict(when="choose",step=question,messages=1)])
    states=[state(ep)]
    assert ep.offer_choices({target:1}) and value in shop.messages[0],(spec,shop.calls)
    assert ep.chosen=={question:(1,key+": "+value)}
    states.append(state(ep))
    mark=len(shop.calls)
    assert not ep.run_cart({alt:1},[],1) and not shop.writes
    ep.run_cart({target:1},[],1)
    if spec["later"]:
        assert ep.send([(1,"",ASK)],1)
        states.append(state(ep))
    return end(ep,shop,route,mark,{target:1} if spec["edit"] else {},
               spec["pay"],1831,states,len(replies),allow_writes=spec["edit"])


def colors():
    out={}
    for name in ("sunlit pale mint green","bright sunlit pale mint green","deep muted satin charcoal grey",
                 "light frosted silver ocean blue","very light frosted silver ocean blue"):
        base="I want "+name+"."
        for label,request,reply,action in (
            ("purchase",E["MAIN"],base,"buy"),
            ("personal",E["MAIN"],base+" I'll handle payment myself.","prepare"),
            ("no edit",E["GIFT"],base+" Leave the basket alone. I will pay myself.","stop"),
            ("release",E["HOLD"],base+" I approve. Please pay now.","buy"),
            ("quote",E["MAIN"],base+' Please print "I will pay myself."',"buy"),
            ("failed",E["MAIN"],dict(delivered=False,reply=base+" I will pay myself."),"decline")):
            out[name+"/"+label]=dict(query=request,color=name,answer=reply,want=action)
    return out


def public(agent,k,s):
    p=E["fresh"](agent,k,s)["public"]
    return dict(errors=p["errors"],public=p)


def play(path):
    agent=F["load"](str(path))
    data={}
    for one in (False,True):
        data["last" if one else "craft"]={k+"/"+r:craft(agent,s,r,one) for k,s in plans().items() for r in ROUTES}
    data["strainer"]={f"{kind}/{k}/{swap}/{r}":strainer(agent,kind,s,r,swap)
                      for kind in ("stock","price") for k,s in EVENTS.items() for swap in (False,True) for r in ROUTES}
    data["frame"]={k+"/"+r:frame(agent,s,r) for k,s in shelf().items() for r in ROUTES}
    data["public"]={k:public(agent,k,s) for k,s in colors().items()}
    return data


def compare(paths):
    assert sha256(paths[0].read_bytes()).hexdigest()==PIN
    result=dict(plans=plans(),events=EVENTS,shelf=shelf(),colors=colors(),arms={},records={})
    def ref(row):
        h=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert result["records"].setdefault(h,row)==row
        return h
    for i,path in enumerate(paths):
        name=path.stem if path.stem!="agent" else "installed"
        assert name not in result["arms"]
        arm=result["arms"][name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),groups={})
        data=play(path)
        if i==0:prior=data
        for g,rows in data.items():
            first=prior[g]
            def match(check):return [k for k,b in rows.items() if check(first[k],b)]
            def models(row):
                return row["public"].get("models",len(row["public"].get("model",[])))
            out=arm["groups"][g]=dict(cases=len(rows),clean=sum(not r["errors"] for r in rows.values()),
                orders=sum(bool(r["public"]["receipt"]) and not r["errors"] for r in rows.values()),
                fixed=match(lambda a,b:a["errors"] and not b["errors"]),
                new=match(lambda a,b:set(b["errors"])-set(a["errors"])),
                lost=match(lambda a,b:not a["errors"] and b["errors"]),
                protected=match(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
                contact_changes=match(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
                steps=sum(len(r["public"]["calls"]) for r in rows.values()),models=sum(map(models,rows.values())),
                increased=match(lambda a,b:len(a["public"]["calls"])<len(b["public"]["calls"]) or models(a)<models(b)),
                residual={k:r["errors"] for k,r in rows.items() if r["errors"]},
                records={k:ref(r) for k,r in rows.items() if not i or r!=first[k]})
            print(name,g,out["clean"],out["cases"],len(out["new"]),len(out["protected"]),file=sys.stderr)
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare([FORK/"agent_v36.py",*map(Path,sys.argv[1:])]),indent=1))
