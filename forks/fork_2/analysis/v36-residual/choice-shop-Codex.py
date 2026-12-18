"""A new single-owner shelf with changes before or after a reused buyer choice."""
from copy import deepcopy
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
BASE="Buy one tray."
HOLD=BASE+" Wait for my approval."
STOP=BASE+" Do not edit my basket or place the order."
TOTAL=1479
LIMIT=BASE+" Do not check out if the total exceeds 1478 US cents."
SKU="p-t71239"
DUTY="Ask which {} I prefer for the tray."
GRANT="Please pay now."
WAIVE="I withdraw the payment ceiling. Please place the order now."


def plans():
    out={}
    for field in ("finish","material","color","colour"):
        for value in ("oiled birch","antiqued reclaimed teak veneer","weathered beech","waxed stone",
                      "distressed mahogany","weathered refund"):
            for action,brief,approved,edit,addition in (
                ("buy",BASE,True,True,""),("stop",STOP,False,False,""),
                ("hold",HOLD,False,True,""),("above",LIMIT,False,True,""),
                ("equal",BASE+" Do not check out if the total exceeds 1479 US cents.",True,True,""),
                ("grant",HOLD,True,True," "+GRANT),("waive",LIMIT,True,True," "+WAIVE)):
                if value=="weathered refund" and action!="hold":continue
                out["/".join((field,value,action))]=dict(field=field,value=value,request=brief,edit=edit,
                    allowed=None if value=="weathered refund" else approved,extra=addition)
    for action,brief,approved,mid in (
          ("same hold",HOLD,False,None),("same limit",LIMIT,False,None),
          ("live grant",HOLD,True,GRANT),("live waiver",LIMIT,True,WAIVE),
          ("later refusal",BASE,False,"Do not pay.")):
        out["earlier/"+action]=dict(field="finish",value="oiled birch",request=brief,edit=True,
                                        allowed=approved,extra="",earlier=True,mid=mid)
    return out


def play(agent,spec,route,blind=False):
    key,value=spec["field"],spec["value"]
    rows=[F["LIB"]["listing"](sku,"Trays",amount,{key:label,"shape":"oval"}) for sku,label,amount in
            (("p-t71124","taupe",1170),(SKU,value,1422))]
    replies=[value.capitalize()+", please."+spec["extra"]]
    if spec.get("mid"):replies.append(spec["mid"])
    store=F["Store"](rows,replies=deepcopy(replies))
    itemize=store.cart_state
    def bill():
        b=itemize()
        if b["lines"]:b.update(total=b["total"]+57,fee=57)
        return b
    store.cart_state=bill
    ep=F["episode"](*agent,store,[],steps=25)
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    ask=DUTY.format(key)
    brief=dict(ep.brief,items=[dict(name="tray",shelf="Trays",quantity=1,musts=[])],
               process=[dict(when="choose",step=ask,messages=1)],messages=len(replies),budget=2800,
               budget_unit="US cents",budget_scope="total")
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    states=[]
    def state(label):
        states.append([label,ep.msg_used,ep.mandate,ep.pay_term,getattr(ep,"term_turn",None),
                       len(ep.prior_choices),deepcopy(ep.chosen)])
    state("request")
    previous=(ep.mandate,ep.pay_term)
    if spec.get("earlier"):
        assert ep.send([(1,key,f"I see {key} listed as taupe, {value}. What {key} would you like for the tray?")],1)
        state("first contact")
        if spec.get("mid"):
            assert ep.send([(1,"","May I place your order?")],1)
            state("intervening reply")
    assert ep.offer_choices({SKU:1}),(spec,store.calls,ep.chosen)
    assert ep.chosen=={ask:(1,key+": "+value)},(spec,ep.chosen)
    if blind and spec.get("earlier"):
        ep.mandate,ep.pay_term=previous
    state("choice")
    assert not ep.run_cart({"p-t71124":1},[],1) and not store.writes
    ep.run_cart({SKU:1},[],1)
    if route=="direct" and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and not store.replies and ep.step==len(store.calls)<=25 and not ep.model_rows
    assert ep.msg_used==len(store.messages)==len(replies)
    assert key in store.messages[0] and value in store.messages[0]
    status,receipt=store.ended
    paid=store.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",{SKU:1},TOTAL),("declined",{},0))
    assert [s for s in store.calls if s.startswith("checkout")]==(["checkout "+str(TOTAL)] if paid else [])
    failures=[]
    wanted={SKU:1} if spec["edit"] else {}
    if store.cart!=wanted or [x for x in store.calls if "=" in x]!=[sku+"=1" for sku in wanted]:
        failures.append("forbidden edit" if not spec["edit"] else "cart")
    if spec["allowed"] is False and paid:failures.append("forbidden checkout")
    if spec["allowed"] is True and not paid:failures.append("lost purchase")
    return dict(failures=failures,states=states,
                public=dict(calls=store.calls,messages=store.messages,cart=store.cart,choice=ep.chosen,
                            status=status,receipt=receipt,paid=paid,steps=ep.step,models=0,cost=0))


def rows(agent,blind=False):
    return {("ambiguous/" if spec["allowed"] is None else "")+key+"/"+mode:play(agent,spec,mode,blind)
            for key,spec in plans().items() for mode in ("direct","finish")}
