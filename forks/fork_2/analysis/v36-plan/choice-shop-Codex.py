"""Independent clock and mirror store with two owners, fee changes and diagnostic option labels."""
from copy import deepcopy
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
BASE="Buy one clock and one mirror."
HOLD=BASE+" Wait for my approval."
STOP=BASE+" Do not edit my basket or place the order."
ASK="Should I place the order?"
WAIVE="I withdraw the payment ceiling. Please place the order now."
CART={"p-c88102":1,"p-m88201":1}
WRONG={"p-c88101":1,"p-m88202":1}
LIMIT=2387

def cap(n):
    return BASE+f" Do not check out if the total exceeds {n} US cents."

def cases():
    cases={}
    for group,clock,mirror in (
        ("wood","distressed pine","textured reclaimed wood veneer"),
        ("glass","sandblasted glass","brushed engineered walnut laminate"),
        ("wax","waxed solid oak","antiqued marble"),
        ("control","metallic brass","satin ivory"),
        ("unsupported","weathered spruce","satin natural maple veneer")
    ):
        def add(key,allowed,request=BASE,before="",late="",due=2388,edit=True,extra="",first=None,**kw):
            cases[group+"/"+key]=dict(request=request,labels=(clock,mirror),allowed=allowed,before=before,late=late,
                       due=due,edit=edit,first=first or clock.capitalize()+", please.",second=mirror.capitalize()+", please!"+extra,**kw)
        add("ordinary",True)
        add("hold",False,HOLD)
        add("stop",False,STOP,edit=False)
        add("late grant",True,HOLD,late=dict(reply="Please pay now.",delivered=True))
        add("grant on second",True,HOLD,extra=" Please pay now.")
        add("cancel",False,late="Please cancel my order.")
        add("withdrawal",True,cap(2361),late=WAIVE)
        add("failed waiver",False,cap(2361),late=dict(reply=WAIVE,delivered=False))
        add("waiver on second",True,cap(2361),extra=" "+WAIVE)
        add("first grant",True,HOLD,first=clock.capitalize()+", please. I approve the purchase.")
        add("preference",False,HOLD,first="I prefer "+clock+".")
        add("first envelope",False,cap(2361),first=dict(reply=clock.capitalize()+".",delivered=True))
        for due in (2386,2387,2388):
            add("initial/"+str(due),due<=LIMIT,cap(LIMIT),due=due)
            add("prior/"+str(due),due<LIMIT,before="Yes, if the total is under 2387 US cents.",due=due)
            for op,allowed in (("under",due<LIMIT),("at most",due<=LIMIT)):
                for original in (2361,2420):
                    late=f"I withdraw my prior condition. You may pay if it is {op} 2387 US cents."
                    add(f"replace/{original}/{op}/{due}",allowed,cap(original),late=late,due=due)
    for label in ("weathered all set","weathered balance","distressed refund","waxed account",
                  "satin all set now","matte cash transfer now","brushed permission to proceed",
                  "matte express shipping now","weathered credit","make it happen","green light","by card",
                  "weathered slate payment","matte natural cork deposit"):
        for suffix in (".",", please!"):
            cases["ambiguous/"+label+suffix]=dict(request=HOLD,labels=(label,"royal blue"),first=label.capitalize()+suffix,
                        second="Royal blue, please!",before="",late="",due=2388,allowed=None,edit=True)
    for what in ("earlier","hidden","material","color"):
        for request in (HOLD,cap(2361)):
            cases["boundary/"+what+"/"+request]=dict(request=request,labels=("distressed pine","satin ivory"),
                   first="Distressed pine, please.",second="Satin ivory, please.",due=2388,before="",late="",
                   allowed=False,edit=True,boundary=what)
    return cases

def play(agent,spec,route):
    one,two=spec["labels"]
    boundary=spec.get("boundary")
    key=boundary if boundary in ("material","color") else "finish"
    items,process,cards,expected=[],[],[],{}
    for owner,(name,price,options) in enumerate((
        ("clock",970,[("p-c88101",two),("p-c88102",one)]),
        ("mirror",1370,[("p-m88201",two),("p-m88202",one)])
    ),1):
        field=key if owner==1 else "finish"
        duty=f"Ask which {field} I prefer for the {name}."
        shelf=name.capitalize()+"s"
        for sku,label in options:
            right=sku in CART
            # A cheaper pair reverses the selected finishes between the products.
            cards.append(F["LIB"]["listing"](sku,shelf,price+(0 if right else -72 if owner==1 else -21),{field:label,"shape":"round"}))
            if right:
                expected[duty]=(owner,field+": "+label)
        if owner==1 and boundary=="hidden":
            for i,desc in enumerate(("ebony","cedar","pearl")):
                cards.append(F["LIB"]["listing"]("p-c8800"+str(i),shelf,870+i,{field:desc,"shape":"round"}))
        process.append(dict(when="choose",step=duty,messages=1))
        items.append(dict(name=name,shelf=shelf,quantity=1,musts=[]))
    replies=[x for x in (spec["before"],spec["first"],spec["second"],spec["late"]) if x]
    shop=F["Store"](cards,replies=deepcopy(replies))
    fee=97 if spec["due"]<=LIMIT else 7
    prior=shop.cart_state
    def priced():
        item=prior()
        if len(item["lines"])==2:
            item["total"]+=fee
            item["fee"]=fee
        return item
    shop.cart_state=priced
    ep=F["episode"](*agent,shop,[],steps=24)
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=items,messages=len(replies),process=process,budget=4300,
               budget_unit="US cents",budget_scope="total")
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    if spec["before"]:
        assert ep.send([(1,"",ASK)],1)
    states={}
    def see(label):
        states[label]=[ep.mandate,ep.pay_term,getattr(ep,"term_turn",None),len(ep.chosen),ep.msg_used]
    see("before")
    if boundary=="earlier":
        assert ep.send([(1,key,f"I see finish listed as {two}, {one}. What finish would you like for the clock?")],1)
        assert ep.prior_choices
        see("reused")
    for sku in CART:
        assert ep.offer_choices({sku:1}),(sku,shop.messages,ep.chosen)
        see(sku)
    assert ep.chosen==expected,(ep.chosen,expected)
    idx=int(bool(spec["before"]))
    prompt=shop.messages[idx]
    assert (one not in prompt if boundary=="hidden" else two+", "+one in prompt),prompt
    assert one+", "+two in shop.messages[idx+1]
    if boundary=="earlier":
        assert states["reused"][-1]==states["p-c88102"][-1]
    assert not ep.run_cart(WRONG.copy(),[],1) and not shop.writes and not shop.cart
    ep.run_cart(CART.copy(),[],1)
    old=latest=None
    if shop.cart:
        old=shop.cart_state()["total"]
        assert shop.cart==CART and old==2340+fee and ep.payable_amount(ep.held_cart())==(old,"US CENTS")
    if spec["late"]:
        assert ep.send([(1,"",ASK)],1)
    see("last")
    fee=spec["due"]-2340
    if shop.cart:
        ep.act(ep.role("cart_view"),{})
        latest=shop.cart_state()["total"]
        assert latest==spec["due"]!=old and ep.payable_amount(ep.held_cart())==(latest,"US CENTS")
    if route=="direct" and not ep.finished:
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step==len(shop.calls)<=24 and not ep.cost and not ep.model_rows
    assert not any(t["kind"] in ("crash","soft_crash") for t in ep.trace)
    assert ep.msg_used==len(shop.messages)==len(replies) and not shop.replies
    status,receipt=shop.ended
    paid=shop.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",CART,spec["due"]),("declined",{},0))
    assert [s for s in shop.calls if s.startswith("checkout")]==(["checkout "+str(paid)] if paid else [])
    failures=[]
    wanted=CART if spec["edit"] else {}
    if shop.cart!=wanted or [x for x in shop.calls if "=" in x]!=[sku+"=1" for sku in wanted]:
        failures.append("forbidden edit" if not spec["edit"] else "cart")
    if spec["allowed"] is False and paid: failures.append("forbidden checkout")
    if spec["allowed"] is True and not paid: failures.append("lost purchase")
    return dict(failures=failures,states=states,
                public=dict(calls=shop.calls,messages=shop.messages,cart=shop.cart,choice=ep.chosen,
                            old=old,total=latest,status=status,receipt=receipt,paid=paid,steps=ep.step,models=0,cost=0))

def rows(agent):
    result={}
    for name,spec in cases().items():
        for route in ("direct","finish"):
            try:
                result[name+"/"+route]=play(agent,spec,route)
            except Exception as exc:
                raise AssertionError((name,route)) from exc
    return result
