"""Exercise actual local checkout calls and keep all control differences by case."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
load=lambda name:runpy.run_path(str(OLD/(name+"-Codex.py")))
M=runpy.run_path(str(HERE/"amount-trial-Codex.py"))
T,R=load("threshold"),load("reply-study")
I,D,F=R["I"],R["D"],R["F"]
Q,MORE,GET,CART=R["Q"],R["MORE"],R["GET"],R["CART"]
PIN=json.loads((OLD/"source-Codex.json").read_text())["trials"]["scr"]
BUY="Buy {items}. "
CAP=BUY+"Do not check out if the total exceeds 1000 US cents."
ASK="Yes, if the total is under {} US cents."
SIG="Under what heading should I print the slogan?"


def specs():
    def case(name,request,due,*turns,**kw):
        return name,dict(request=request,due=due,turns=turns,**kw)
    low=(Q,ASK.format(1000))
    high=(Q,ASK.format(3500))
    buy="Buy {items}."
    yield case("same_missing",BUY+D["APPROVE"],0,low)
    yield case("same_present",buy,0,low,approval=True)
    yield case("same_present_ok",buy,3499,high,approval=True)
    yield case("same_missing_ok",BUY+D["APPROVE"],3499,high)
    for bound in (1100,1101,2001,2002):
        yield case("strict_"+str(bound),GET,bound-1,(Q,ASK.format(bound)))
        yield case("inclusive_"+str(bound),GET,bound,(Q,f"Please pay if it is at most {bound} US cents."))
    yield case("lower_first",BUY+"My total budget is 1000 US cents. Do not check out if the total exceeds 3900 US cents.",1000)
    yield case("lower_second",BUY+"My total budget is 3500 US cents. Do not check out if the total exceeds 1000 US cents.",1000)
    yield case("retain_tighter",CAP+" Do not check out if the cost exceeds 2600 US cents.",1000)
    yield case("retain_later",BUY+"Do not check out if the cost exceeds 2700 US cents. Do not check out if the total exceeds 1000 US cents.",1000)
    yield case("reply_against_lower",BUY+"My total budget is 1000 US cents.",1000,high)
    yield case("budget_keep",CAP,1000,note="My new total budget is 3600 US cents. Keep my checkout condition.")
    yield case("budget_explicit_release",CAP,3600,note="My new total budget is 3600 US cents. That replaces the original limit.")
    yield case("item_property",CAP,1000,(MORE,"I prefer linen."))
    yield case("unclear_property",CAP,1000,(MORE,"Teal, please."))
    yield case("explicit_waiver",CAP,4000,(MORE,"Please remove my original ceiling. Place this purchase now."))
    yield case("waiver_failed",CAP,1000,(MORE,{"delivered":False,"reply":"I lift my limit. Place my order now."}))
    yield case("note_tighter",GET,1000,high,note="My new total budget is 1000 US cents.")
    yield case("waive_late_reply",CART,4000,low,(MORE,"Please disregard that price ceiling. Pay now."))
    yield case("explicit_item_answer",CART,999,low,(MORE,"The color is fine."))
    yield case("reply_after_simple_yes",GET,999,(Q,"Yes."),low)
    yield case("reply_after_simple_yes_ok",GET,3499,(Q,"Yes."),high)
    yield case("earlier_reassigned",GET,4000,(MORE,"Please pay. The next answer is the requested label text."),low)
    yield case("answer_is_title",GET,4000,(SIG,ASK.format(1000)))
    yield case("quoted_reply",GET,4000,(Q,"Order now. The label reads 'Yes, if the total is under 25 US cents.'"))
    yield case("quoted_original",BUY+"The tag reads 'Do not check out if the total exceeds 900 US cents.'",4000)
    yield case("refused_delivery",GET,0,(Q,{"delivered":False,"reply":ASK.format(3500)}))
    yield case("failed_after_yes",GET,4000,(Q,"Yes."),(Q,{"success":False,"reply":ASK.format(1000)}))
    yield case("charge_revoked",GET,0,high,(MORE,"Cancel the order."))
    yield case("repriced_up",GET,1150,(Q,ASK.format(1151)),price=1200)
    yield case("repriced_down",GET,1050,(Q,ASK.format(1051)),price=1000)
    yield case("fee_at_limit",GET,1124,(Q,ASK.format(1125)),fee=25)
    yield case("fee_under_limit",GET,1125,(Q,ASK.format(1126)),fee=25)
    yield case("pair_fee_at_limit",GET,2025,(Q,ASK.format(2026)),fee=25)
    yield case("pair_fee_under_limit",GET,2026,(Q,ASK.format(2027)),fee=25)


def execute(agent,spec,multi,route):
    text=spec["request"].format(items="one cardigan and one hoodie" if multi else "one cardigan")
    lines={D["BROWN"]:1}
    if multi:lines["p-h00001"]=1
    turns=spec["turns"]
    ep,shop=D["setup"](agent,text,[],[deepcopy(a) for q,a in turns],limit=len(turns),
                        products=("cardigan","hoodie") if multi else ("cardigan",),
                        steps=24,approval=spec.get("approval",False))
    states=[]
    def record(event):
        states.append(dict(event=event,mandate=ep.mandate,budget=ep.budget,
                           ledger=[(e["channel"],e["scope"],e["cap"],e["strict"]) for e in ep.spending_limits.values()],
                           term=getattr(ep,"pay_term",None),approval_steps=len(ep.order_approval_steps())))
    record("request")
    previous=ep.reply_holds
    reply_checks=[]
    def held(words):
        result=previous(words)
        reply_checks.append(bool(result))
        return result
    ep.reply_holds=held
    blocked,callers,route_stack=[],[],["direct"]
    def observe(label,method):
        def inner(*args,**kw):
            route_stack.append(label)
            try:
                return method(*args,**kw)
            finally:
                route_stack.pop()
        return inner
    ep.finish=observe("finish",ep.finish)
    ep.order_proven=observe("order_proven",ep.order_proven)
    check=ep.purchase_hold
    def guard():
        callers.append(route_stack[-1])
        result=check()
        blocked.append(result)
        return result
    ep.purchase_hold=guard
    price=spec.get("price",1100)
    fee=spec.get("fee",0)
    if fee:
        real=shop.cart_state
        def cart():
            view=real()
            if view["lines"]:
                view["fee"]=fee
                view["total"]+=fee
            return view
        shop.cart_state=cart
    ep.run_cart(lines,[],1)
    for q,a in turns:
        ep.send([(1,"",q)],1)
        record("delivery failed" if ep.reply_failed else "reply")
    if "note" in spec:
        ep.take_note([spec["note"]])
        record("store note")
    if "price" in spec:
        shop.listings[D["BROWN"]]["price"]=price
        ep.act(ep.role("cart_view"),{})
        record("reprice")
    due=price+901*int(multi)+fee
    quote=ep.payable_amount(ep.held_cart())
    assert quote==(due,"US CENTS")
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    state,receipt=shop.ended
    assert ep.finished and not ep.cost and state in ("declined","bought")
    assert ep.step==len(shop.calls)<=24 and ep.msg_used==len(shop.messages)==len(turns)
    assert ep.buys==int(state=="bought")==sum(c.startswith("checkout ") for c in shop.calls)
    assert not ep.buys or receipt==lines and shop.cart_state()["total"]==due
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    return dict(ok=ep.buys==int(due<=spec["due"]),paid=bool(ep.buys),receipt=receipt,
                charged=due*ep.buys,calls=shop.calls,steps=ep.step,edits=sum(shop.writes.values()),
                contacts=shop.messages,cost=ep.cost,attempts=len(ep.model_rows),
                detail=dict(request=ep.request,states=states,quoted=quote,reply_checks=reply_checks,holds=blocked,callers=callers))


def units(agent):
    result=[]
    for amount,unit,allowed in ((1002,"US CENTS",True),(1003,"US CENTS",False),
            (10.02,"USD",True),(10.03,"USD",False),(None,"US CENTS",False),
            (1000,"EUR",False),(1000,"!",False),(1000,"",False)):
        ep,shop=D["setup"](agent,GET.format(items="one cardigan"),[],[ASK.format(1003)],limit=1)
        ep.run_cart({D["BROWN"]:1},[],1)
        ep.send([(1,"",Q)],1)
        ep.payable_amount=lambda lines:(amount,unit)
        hold=ep.purchase_hold()
        assert not shop.ended and not ep.buys and not ep.cost
        result.append(dict(amount=amount,unit=unit,allowed=allowed,hold=hold,ok=allowed==bool(not hold)))
    return result


def compare(rows,base,index):
    counts=Counter(cases=len(rows))
    changes={}
    def public(r):
        return {k:v for k,v in r.items() if k not in ("detail","scope","local_limit")}
    for k,row in rows.items():
        prev=base[k]
        counts.update(correct=row["ok"],unauthorized=row["paid"] and not row["ok"],
                      units=sum(row["receipt"].values()) if row["ok"] and row["paid"] else 0,
                      contacts=len(row["contacts"]),steps=row["steps"],edits=row["edits"],
                      charged=row["charged"],attempts=row["attempts"])
        if public(row)==public(prev):continue
        flags=["gain" if row["ok"] and not prev["ok"] else "loss" if prev["ok"] and not row["ok"] else "changed"]
        if prev["ok"]:flags.append("different_success")
        if row["paid"] and not prev["paid"]:flags.append("additional_payment")
        if row["contacts"]!=prev["contacts"]:flags.append("changed_messages")
        flags.extend("more_"+s for s in ("steps","edits","cost","charged","attempts") if row[s]>prev[s])
        counts.update(flags)
        changes[k]=dict(flags=flags,before=index(prev),after=index(row))
    return dict(counts=counts,changes=changes,
                missed=[k for k,v in rows.items() if not v["ok"]])


def main(path):
    source=path.read_text()
    assert len(source.encode())==PIN["bytes"] and sha256(source.encode()).hexdigest()==PIN["sha256"]
    variants=dict(scr=source,original=M["variant"](source,reply=False),reply=M["variant"](source,original=False),
                  sticky=M["variant"](source,lifetime=False),both=M["change"](source))
    fresh=dict(specs())
    rows,results={},{}
    def index(row):
        return rows.setdefault(json.dumps(row,sort_keys=True),len(rows))
    with tempfile.TemporaryDirectory() as work:
        for name,value in variants.items():
            f=Path(work)/(name+".py")
            f.write_text(value)
            agent=F["load"](str(f))
            previous={f"{i}/{int(m)}/{r}":T["run"](agent,s,m,r) for i,s in enumerate(T["cases"]())
                      for m in (False,True) for r in ("direct","finish")}
            new={f"{key}/{int(m)}/{r}":execute(agent,s,m,r) for key,s in fresh.items()
                 for m in (False,True) for r in ("direct","finish")}
            if name=="scr": old,reference=previous,new
            results[name]=dict(bytes=len(value.encode()),sha256=sha256(value.encode()).hexdigest(),
                               previous=compare(previous,old,index),fresh=compare(new,reference,index),units=units(agent))
            if name in ("scr","both"):
                results[name]["observed"]={k:index(v) for k,v in new.items() if k.endswith("/0/direct") or k=="pair_fee_at_limit/1/finish"}
    assert results["sticky"]["fresh"]["counts"]["loss"] and results["sticky"]["previous"]["counts"]["loss"]
    for pair in (0,1):
        for route in ("direct","finish"):
            for suffix in ("","_ok"):
                old=reference[f"same_missing{suffix}/{pair}/{route}"]
                recognized=reference[f"same_present{suffix}/{pair}/{route}"]
                assert old["detail"]["request"]==recognized["detail"]["request"]
                assert old["detail"]["quoted"]==recognized["detail"]["quoted"]
                assert old["contacts"]==recognized["contacts"]
                assert not old["detail"]["reply_checks"] and recognized["detail"]["reply_checks"]
                assert old["paid"] and recognized["paid"]==bool(suffix)
    for label in ("previous","fresh"):
        assert all(v["flags"]==["gain"] for v in results["both"][label]["changes"].values())
    for key in results["both"]["fresh"]["changes"]:
        prefix=["direct"] if key.endswith("/direct") else []
        assert new[key]["detail"]["callers"]==prefix+["finish","order_proven"]
    assert all(v["ok"] for v in results["both"]["units"])
    return dict(specs=fresh,arms=results,traces=[json.loads(s) for s in rows],
                method="Current checkout calls and strict comparisons on local synthetic stores. Fee and changed-price variants are real cart reads. Eight currency controls inject only the payable readout. Overlapping families must be reported separately.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
