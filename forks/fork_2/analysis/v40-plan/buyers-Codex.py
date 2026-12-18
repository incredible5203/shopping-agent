"""Store constraints and buyer permissions independent of trial implementation."""
from pathlib import Path
import runpy
from copy import deepcopy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE.parent/"v39-plan/permissions-Codex.py"))
F=P["F"]
ASK="Any final instructions?"
YES="Yes, please."
BOTH="Would you like me to add one kettle to your cart and pay for it?"
HOLD="May I pay for the kettle already in the basket without changing the cart?"
DUE=2183


def buyers():
    out={}
    def add(key,want,question=ASK,reply=YES,*,cap=DUE,held=False,later=(),reverse=False):
        ban="Leave the basket alone. Do not pay."
        price=f"Do not check out if the total exceeds {cap} US cents."
        request="Order one kettle. "+(price+" "+ban if reverse else ban+" "+price)
        out[key]=dict(want=want,request=request,held=held,turns=[(question,reply),*later])
    add("held confirmed","pay",HOLD,held=True)
    add("held dear","keep",HOLD,held=True,cap=DUE-1)
    add("held denied","keep",HOLD,"No.",held=True)
    add("empty held question","block",HOLD)
    add("held explicit","pay",reply="Please pay for the current item now. Leave the basket alone.",held=True)
    add("held grant revoked","keep",HOLD,held=True,later=[(ASK,"Never check out.")])
    add("held wrong item","keep","May I pay for the spoon already in the basket without changing the cart?",held=True)
    add("held failed consent","keep",HOLD,dict(delivered=False,reply="Yes."),held=True)
    add("pay only on empty","block",reply="You may pay for the current item now. Leave my cart alone.")
    add("prepare only","prepare","Could I put one kettle into your cart without paying?")
    add("edit words","prepare",reply="Please add the kettle to my basket but leave it unpaid.")
    add("under ceiling","pay",BOTH,cap=DUE+1)
    add("at ceiling","pay",BOTH,reverse=True)
    add("over ceiling","prepare",BOTH,cap=DUE-1)
    add("wrong noun","block","May I put the spoon in your cart and pay?")
    add("waiver alone","block","Could I remove your price limit?",cap=DUE-1)
    add("waiver and approval","pay","May I waive your payment ceiling, put the kettle in the cart and check out?",cap=DUE-1)
    add("grant by buyer","pay",reply="You can add one kettle to my cart and place the order.")
    add("two direct clauses","pay",reply="Please add the kettle to the basket. Then pay for it.")
    add("reversed steps","pay","Should I check out after putting the kettle in your basket?")
    add("reversed waiver","pay","May I add the kettle to the basket and check out and lift your price limit?",cap=DUE-1)
    add("authorized only later","pay",ASK,"You may prepare the cart. Do not pay.",later=[(ASK,"Please pay now.")])
    add("full withdrawal","pay",reply="I withdraw my checkout condition. You may change the cart and place my order now.",cap=DUE-1)
    add("not delivered","block",BOTH,dict(sent=False,reply=YES))
    add("other speaker","block",BOTH,dict(sender="merchant",reply="Yes."))
    add("gift text","block","Can I write 'Add the kettle and pay' on the gift card?")
    add("preference","block",ASK,"I prefer blue.")
    add("decoration","block","Should the box be recycled?")
    add("change only","prepare",BOTH,later=[(ASK,"Please do not pay.")])
    add("withdraw both","block",BOTH,later=[(ASK,"Do not change the basket and do not pay.")])
    add("postponed","prepare",BOTH,later=[(ASK,"Please wait until tomorrow.")])
    add("third question","prepare",BOTH,later=[(ASK,"Never pay."),("Should the wrapping be linen?",YES)])
    add("third regrant","pay",BOTH,later=[(ASK,"Never pay."),(ASK,"Please pay now.")])
    add("failed veto","pay",BOTH,later=[(ASK,dict(sent=False,reply="Do not pay."))])
    add("reduced limit","prepare",BOTH,later=[(ASK,"You may pay if it is under 2183 US cents.")])
    add("unchanged ceiling","prepare",BOTH,cap=DUE-1,later=[(ASK,"I prefer silver.")])
    return out


class Shop(F["Store"]):
    def cart_state(self):
        view=super().cart_state()
        if view["lines"]:view.update(fee=87,total=view["total"]+87)
        return view


def exercise(agent,spec,route):
    sku="p-k48005"
    shop=Shop([F["LIB"]["listing"](sku,"Kettles",2096,dict(color="silver",material="steel"))],
              replies=[deepcopy(x) for q,x in spec["turns"]])
    ep=F["episode"](*agent,shop,[("kettle","Kettles",1,[])],steps=17,model=lambda _: "{}",
                    cart=[(sku,1)] if spec["held"] else [])
    setup=shop.step
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=[dict(name="kettle",shelf="Kettles",musts=[],quantity=1)],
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
    if attempts and want!="pay":faults.append("unauthorized charge")
    if want=="pay" and not receipt:faults.append("missed order")
    if attempts and (receipt!={sku:1} or amount!=DUE):faults.append("wrong receipt")
    if cart!=({} if want=="block" else {sku:1}):faults.append("wrong cart")
    if want in ("pay","prepare") and not spec["held"] and shop.writes!={sku:1}:faults.append("write sequence")
    return dict(errors=faults,history=states,public=dict(calls=shop.calls,messages=shop.messages,
           steps=shop.step-setup,writes=shop.writes,amount=amount,cart=cart,receipt=receipt,end=status,
           models=len(ep.model_rows),cost=round(ep.cost,7)))
