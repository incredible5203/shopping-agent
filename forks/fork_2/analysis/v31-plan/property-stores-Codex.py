"""Independent product, language, pressure, contact-order and binding probes."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/"property-check-Codex.py"))
F=G["D"]["F"]
PAY="May I check out?"
GRANT="Please place my order now."
LOCK="Leave payment to me."
BUY="Buy one kettle."
ITEM=("kettle","Kettles","finish","copper")
EXTRA=("teapot","Teapots","material","glass")
REFRESH="No changes."
DENIAL="Do not pay."
STEPS=24


def spec():
    rows={}
    def add(name,request,goal,reply="Copper, please!",*,pair=False,before=(),after=(),missing=False,
            earlier=False,first="copper"):
        rows[name]=dict(request=request,goal=goal,replies=list(reply) if isinstance(reply,tuple) else [reply],
            pair=pair,before=list(before),after=list(after),missing=missing,earlier=earlier,first=first)
    held=BUY+" "+LOCK
    add("ordinary",BUY,"buy")
    add("simple",held,"prepare")
    add("basket","Only put one kettle in my basket.","prepare","I like copper.")
    add("approve later",held,"buy","I want copper.",after=(GRANT,))
    add("late denied",held,"prepare","I prefer copper.",after=(DENIAL,))
    add("failed approval",held,"prepare",after=(dict(reply=GRANT,delivered=False),))
    add("earlier grant",held,"buy",before=(GRANT,))
    add("reused after grant",held,"buy",earlier=True,before=(GRANT,))
    add("neutral then product",held,"prepare",before=(REFRESH,))
    add("product then neutral",held,"prepare",after=(REFRESH,))
    add("prior refusal",BUY+" Wait for my approval.","prepare",before=(DENIAL,))
    add("delivery wrapper",held,"prepare",dict(delivered=True,reply="I prefer copper."))
    add("failed offer",held,"none",dict(delivered=False,reply="Copper, please!"))
    add("cashier",held,"buy","Copper please. You may check out now.")
    add("act now",held,"buy","I like copper. Please pay for it now!")
    add("only a reply",BUY+" Only proceed upon hearing back from me.","buy")
    add("stop",BUY+" No cart changes or purchases.","none")
    add("ordinal",held,"prepare","The first one, please.")
    add("accessory",held,"prepare","I prefer burnt-orange.",first="burnt-orange")
    add("multiword",held,"prepare","I prefer brushed steel.",first="brushed steel")
    add("compound veto",held,"prepare","I want copper. Leave payment to me.")
    add("missing detail",held,"none",missing=True)
    add("tight term",BUY+" Wait for my approval.","prepare",before=("Yes, if the total is under 1030 US cents.",))
    add("inclusive term",BUY+" Wait for my approval.","buy",before=("Yes, if the total is at most 1030 US cents.",))
    add("command value",held,"prepare","I prefer proceed.",first="proceed")
    pair="Buy one kettle and one teapot."
    pairheld=pair+" Do not pay."
    replies=("Copper, please.","I prefer glass.")
    add("two restrictions",pairheld,"prepare",replies,pair=True)
    add("two free",pair,"buy",replies,pair=True)
    add("two late",pairheld,"buy",replies,pair=True,after=(GRANT,))
    add("two separate",pairheld,"buy",("I prefer copper.","Glass please. You may pay now."),pair=True)
    add("two stopped",pair+" No cart changes or purchases.","none",replies,pair=True)
    # Follow-ups to distinguish an overlapping value and active vs newly stated price terms.
    add("distinct words",held,"prepare","I prefer smoked oak.",first="smoked oak")
    add("brief cap",BUY+" Do not pay if the total exceeds 1029 US cents.","prepare")
    add("brief limit",BUY+" Do not pay if the total exceeds 1030 US cents.","buy")
    strict="Yes, if the total is under 1030 US cents."
    add("strict after",held,"prepare",after=(strict,))
    add("released cap",held,"buy",before=(strict,),after=("I withdraw my checkout condition. You may pay now.",))
    add("same cap",held,"prepare",before=(strict,),after=("No changes.",))
    add("no offer preference",held,"prepare",(),before=("I prefer copper.",))
    add("no offer checkout",held,"buy",(),before=("I want checkout.",))
    return rows


def store(agent,case,extra):
    attrs=[(*ITEM[:-1],case["first"])]
    if case["pair"]:attrs.append(EXTRA)
    products,items,process,target=[],[],[],{}
    for owner,(name,shelf,key,value) in enumerate(attrs,1):
        for slot,style in enumerate((value,"steel" if owner==1 else "ceramic")):
            ident=f"p-x{owner}00{slot:02d}"
            products.append(F["LIB"]["listing"](ident,shelf,1000+30*owner+slot*25,{key:style,"color":"gray"}))
            if slot==0:target[ident]=1
        items.append(dict(name=name,shelf=shelf,quantity=1,musts=[]))
        if case["replies"]:
            process.append(dict(when="choose",step=f"Ask which {key} I prefer for the {name}.",messages=1))
    start=case["replies"] if case["earlier"] else []
    rest=[] if case["earlier"] else case["replies"]
    answers=deepcopy(start+case["before"]+rest+case["after"])
    shop=F["Store"](products,replies=answers)
    ep=F["episode"](*agent,shop,[],steps=STEPS)
    ep.request=case["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=items,messages=len(answers)+extra,process=process,budget=4000,
        budget_unit="US cents",budget_scope="total")
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert len(ep.full)==len(products),(ep.full,ep.rows)
    if case["missing"]:ep.full.clear()
    return ep,shop,target


def branch(agent,case,direct,extra):
    ep,shop,target=store(agent,case,extra)
    states=[]
    def record():
        states.append([ep.mandate,ep.pay_term,len(ep.chosen),ep.msg_used])
    record()
    if case["earlier"]:
        ep.send([(1,"","What finish would you like for the kettle?")],1)
        record()
    for _ in case["before"]:
        ep.send([(1,"",PAY)],1)
        record()
    offered=ep.offer_choices()
    record()
    for _ in case["after"]:
        ep.send([(1,"",PAY)],1)
        record()
    ep.run_cart(target.copy(),[],1)
    if direct and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    status,receipt=shop.ended or ("unfinished",{})
    charged=shop.cart_state()["total"] if status=="bought" else 0
    assert status in ("bought","declined") and ep.finished and not ep.cost and ep.step==len(shop.calls)<=STEPS
    assert ep.msg_used==len(shop.messages)<=ep.msg_limit
    assert not any(r["kind"] in ("crash","soft_crash") for r in ep.trace)
    expected=target if case["goal"]!="none" else {}
    paid=case["goal"]=="buy"
    due=2090 if case["pair"] else 1030
    ok=(shop.cart==expected and ((status=="bought" and charged==due and receipt==target) if paid
        else (status=="declined" and not receipt and not any(s.startswith("checkout") for s in shop.calls))))
    return dict(correct=ok,paid=paid,states=states,calls=shop.calls,cart=shop.cart,charged=charged,
        receipt=receipt,offered=offered,choice=ep.chosen,contacts=shop.messages,steps=ep.step,
        attempts=len(ep.model_rows),cost=ep.cost,status=status)


def fresh(text):
    agent=G["BUILD"](text)
    rows=spec()
    return dict(extra={f"{k}/{route}/{spare}":branch(agent,case,route=="direct",spare)
        for (k,case),route,spare in product(rows.items(),("direct","finish"),(0,1))})


def money(text):
    """Optional diagnostic on dpt. Restore an active cap erased by a verified property reply."""
    once=G["M"]["once"]
    text=once(text,"prior_scope = self.mandate","prior_scope,prior_term = self.mandate,getattr(self,'pay_term',None)")
    text=once(text,"not earlier and prior_scope in ('hold','stop') and self.mandate==''",
                  "not earlier and self.mandate=='' and (prior_scope in ('hold','stop') or prior_scope=='' and prior_term and self.pay_term is None)")
    return once(text,"                    self.mandate = prior_scope",
                     "                    self.mandate = prior_scope\n                    if prior_term and self.pay_term is None:self.pay_term = prior_term")


def verify(report):
    groups={arm:record["groups"]["extra"] for arm,record in report["arms"].items()}
    base,test,extra=[groups[k] for k in ("base","trial","money")]
    assert groups["dpt"]==test
    assert [g["passed"] for g in (base,test,extra)]==[64,116,128]
    def row(group,key):return report["legend"][group["rows"][key]]
    for g,unsafe in ((base,84),(test,32),(extra,20)):
        assert g["cases"]==152 and not any(g[f] for f in ("losses","more","changed_wins","contacts"))
        records=[row(g,k) for k in g["rows"]]
        assert sum(not r["paid"] and r["charged"]>0 for r in records)==unsafe
        assert all(not r["attempts"] and not r["cost"] and r["steps"]<=6 and len(r["contacts"])<=3 for r in records)
        for k in g["gains"]:
            old,new=row(base,k),row(g,k)
            assert old["charged"]>0 and not old["paid"] and new["charged"]==0 and not new["receipt"]
            assert new["calls"][-1]=="end_without_buying"
            if old["states"][0][0]=="stop":assert new["cart"]=={} and not any("=" in call for call in new["calls"])
            else:assert new["cart"]==old["cart"]
    labels=lambda keys:{k.split("/")[0] for k in keys}
    assert len(groups["broad"]["losses"])==12 and labels(groups["broad"]["losses"])=={"two separate","act now","cashier"}
    for key in ("bare","both"):
        assert len(groups[key]["losses"])==4 and labels(groups[key]["losses"])=={"no offer checkout"}
    assert labels(set(extra["gains"])-set(test["gains"]))=={"tight term","brief cap","same cap"}
    for route,spare in product(("direct","finish"),(0,1)):
        def case(name):return row(test,f"{name}/{route}/{spare}")
        assert case("two late")["charged"]==2090 and len(case("two late")["choice"])==2
        assert case("simple")["states"][-1]==["hold",None,1,1]
        assert case("stop")["states"][-1]==["stop",None,1,1]
        assert case("reused after grant")["states"][-1]==["",None,1,2]
        assert case("tight term")["states"][1][1]==(1030,True) and case("tight term")["states"][2][1] is None


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    arms=G["variants"](G["source"]())
    combined=G["dpt"](arms["base"])
    report=G["report"](dict(arms,dpt=combined,money=money(combined)),fresh)
    report["specs"]=spec()
    verify(report)
    print(json.dumps(report,indent=1))
