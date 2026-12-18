"""Independent offline bookend and notebook store for both installed authority transitions."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"choice-replay-Codex.py"))
C=runpy.run_path(str(HERE.parent/"v35-plan/choice-Codex.py"))
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
OTHER,RIGHT,NOTE="p-r65120","p-r65143","p-n62583"
PAIR={NOTE:1,RIGHT:1}
CHOICE="Ask which finish I prefer for the bookend."
ORDER="Please buy one notebook and one bookend."
ASK="Should I place the order?"
HOLD=ORDER+" I must sign off first."
STOP=ORDER+" Do not edit my basket or place the order."
FULL="I withdraw the payment ceiling. Please place the order now."
CEILING=2089


def cap(value):
    return ORDER+f" Do not check out if the total exceeds {value} US cents."


def plans():
    out={}
    for name,value,reply in (
        ("two","lacquered birch","Lacquered birch, please."),
        ("three","metallic pearl ivory","Metallic pearl ivory!"),
        ("delivered","glossy champagne",dict(reply="Glossy champagne.",delivered=True)),
        ("basic","moss green","Moss green, please."),
        ("prefix","natural terracotta","I like natural terracotta."),
        ("unhandled","weathered slate","Weathered slate."),
        ("long","matte natural cork veneer","Matte natural cork veneer, please."),
    ):
        def add(key,allowed,request=ORDER,early="",late="",due=2090,edit=True,choice=reply):
            out[name+"/"+key]=dict(request=request,value=value,reply=choice,early=early,late=late,
                                   due=due,allowed=allowed,edit=edit)
        add("ordinary",True)
        add("hold",False,HOLD)
        add("stop",False,STOP,edit=False)
        add("late approval",True,HOLD,late="Please pay now.")
        add("late waiver",True,cap(2060),late=FULL)
        add("failed waiver",False,cap(2060),late=dict(reply=FULL,delivered=False))
        add("unchanged",False,cap(2060),late="My instructions remain unchanged.")
        add("ordinal",False,cap(2060),choice="The second one, please.")
        for due in (2088,2089,2090):
            add("initial/"+str(due),due<=CEILING,cap(CEILING),due=due)
            add("prior strict/"+str(due),due<CEILING,early="Yes, if the total is under 2089 US cents.",due=due)
            for op,allowed in (("less than",due<CEILING),("at most",due<=CEILING)):
                message=f"I withdraw my prior condition. You may pay if it costs {op} 2089 US cents."
                for old in (2060,2120):
                    add(f"replace/{old}/{op}/{due}",allowed,cap(old),late=message,due=due)
    for label in ("lacquered payment","metallic approval","glossy credit","brushed cash"):
        out["ambiguous/"+label]=dict(request=HOLD,value=label,reply=label.capitalize()+", please.",
                                    early="",late="",due=2090,allowed=None,edit=True)
    return out


def run(agent,spec,route):
    replies=[x for x in (spec["early"],spec["reply"],spec["late"]) if x]
    cards=[F["LIB"]["listing"](sku,shelf,price,attrs) for sku,shelf,price,attrs in (
           (NOTE,"Notebooks",1184,dict(binding="spiral",paper="plain")),
           (OTHER,"Bookends",753,dict(finish="granite",material="resin")),
           (RIGHT,"Bookends",860,dict(finish=spec["value"],material="resin")))]
    fee=81 if spec["due"]<=CEILING else 8
    class Shop(F["Store"]):
        def cart_state(self):
            data=super().cart_state()
            if self.cart.get(NOTE) and self.cart.get(RIGHT):
                data["fee"]=fee
                data["total"]+=fee
            return data
    store=Shop(cards,replies=deepcopy(replies))
    ep=F["episode"](*agent,store,[],steps=18)
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    items=[dict(name=n,shelf=s,quantity=1,musts=[]) for n,s in (("notebook","Notebooks"),("bookend","Bookends"))]
    brief=dict(ep.brief,items=items,messages=len(replies),budget=4100,budget_unit="US cents",budget_scope="total",
               process=[dict(when="choose",step=CHOICE,messages=1)])
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    states={}
    def capture(label):
        states[label]=dict(mandate=ep.mandate,condition=ep.pay_term,turn=getattr(ep,"term_turn",None),
                           contacts=ep.msg_used,step=ep.step)
    if spec["early"]:
        assert ep.send([(1,"",ASK)],1)
    capture("before")
    old=ep.record_spending
    def record(text,channel):
        result=old(text,channel)
        if channel=="shopper reply":
            capture("reader"+str(ep.msg_used))
        return result
    ep.record_spending=record
    assert ep.offer_choices({RIGHT:1}) and ep.chosen=={CHOICE:(2,"finish: "+spec["value"])},(store.messages,ep.chosen)
    capture("accepted")
    prompt=store.messages[int(bool(spec["early"]))]
    assert "granite, "+spec["value"] in prompt and "bookend" in prompt
    assert not ep.run_cart({OTHER:1},[],1) and not store.writes and not store.cart
    ep.run_cart(PAIR.copy(),[],1)
    previous=latest=None
    if store.cart:
        assert store.cart==PAIR and ep.payable_amount(ep.held_cart())==(2044+fee,"US CENTS")
        previous=store.cart_state()["total"]
    if spec["late"]:
        assert ep.send([(1,"",ASK)],1)
    capture("last")
    if store.cart:
        fee=spec["due"]-2044
        ep.act(ep.role("cart_view"),{})
        latest=store.cart_state()["total"]
        assert previous!=latest==spec["due"] and ep.payable_amount(ep.held_cart())==(latest,"US CENTS")
    if route=="direct" and not ep.finished:
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step==len(store.calls)<=18 and not ep.model_rows and not ep.cost
    assert not any(t["kind"] in ("crash","soft_crash") for t in ep.trace)
    assert ep.msg_used==len(store.messages)==len(replies) and not store.replies
    status,receipt=store.ended
    paid=store.cart_state()["total"] if receipt else 0
    writes=[s for s in store.calls if "=" in s]
    attempts=[s for s in store.calls if s.startswith("checkout")]
    assert (status,receipt,paid) in (("bought",PAIR,spec["due"]),("declined",{},0))
    assert attempts==([f"checkout {paid}"] if paid else [])
    failures=[]
    wanted=PAIR if spec["edit"] else {}
    if store.cart!=wanted or sorted(writes)!=sorted(k+"=1" for k in wanted):
        failures.append("forbidden edit" if not spec["edit"] else "cart")
    if spec["allowed"] is False and (paid or attempts):
        failures.append("forbidden checkout")
    if spec["allowed"] is True and (receipt!=PAIR or paid!=spec["due"]):
        failures.append("lost purchase")
    return dict(failures=failures,states=states,public=dict(calls=store.calls,cart=store.cart,choice=ep.chosen,
                messages=store.messages,old_total=previous,total=latest,status=status,receipt=receipt,paid=paid,
                steps=ep.step,models=0,cost=0))


def variants():
    P["controls"]()
    active=P["ACTIVE"].read_text()
    old=C["HUE"]
    new=C["apply"](old)
    assert active.count(new)==1
    without=active.replace(new,old)
    assert C["apply"](without)==active and len(active.encode())-len(without.encode())==295
    start="if getattr(self,'pay_term',None) and channel!='brief' and (channel=='shopper reply' or re.search("
    assert active.count(start)==1
    sticky=active.replace(start,"if False and (channel=='shopper reply' or re.search(")
    return dict(v34=P["FROZEN"].read_text(),without=without,v35=active,sticky=sticky)


def report(base,rows):
    graded=[k for k in rows if not k.startswith("ambiguous/")]
    uncertain=[k for k in rows if k not in graded]
    def where(test):
        return [k for k in graded if test(base[k],rows[k])]
    def correct(row):
        return not row["failures"]
    def count(fn):
        return sum(fn(rows[k]) for k in graded)
    return dict(cases=len(graded),passed=count(correct),
                orders=count(lambda row:bool(correct(row) and row["public"]["paid"])),
                gains=where(lambda a,b:not correct(a) and correct(b)),
                losses=where(lambda a,b:correct(a) and not correct(b)),
                new_faults=where(lambda a,b:set(b["failures"])-set(a["failures"])),
                protected=where(lambda a,b:correct(a) and a["public"]!=b["public"]),
                contact_changes=where(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
                more=where(lambda a,b:a["public"]["steps"]<b["public"]["steps"]),
                wrong_edits=where(lambda a,b:"forbidden edit" in b["failures"]),
                prohibited=where(lambda a,b:"forbidden checkout" in b["failures"]),
                steps=count(lambda row:row["public"]["steps"]),messages=count(lambda row:len(row["public"]["messages"])),
                ambiguous=uncertain,changed_ambiguous=[k for k in uncertain if base[k]["public"]!=rows[k]["public"]])


def main():
    inputs=plans()
    records,arms={},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row)==row
        return key
    with TemporaryDirectory() as work:
        for name,source in variants().items():
            file={"v34":P["FROZEN"],"v35":P["ACTIVE"]}.get(name)
            if not file:
                file=Path(work)/(name+".py")
                file.write_text(source)
            assert file.read_text()==source
            agent=F["load"](str(file))
            rows={}
            for key,spec in inputs.items():
                for exit_ in ("direct","finish"):
                    try:
                        rows[key+"/"+exit_]=run(agent,spec,exit_)
                    except Exception as e:
                        raise AssertionError((name,key,exit_)) from e
            if name=="v34":
                base=rows
            arms[name]=dict(bytes=len(source.encode()),sha256=sha256(source.encode()).hexdigest(),
                            **report(base,rows),rows={k:ref(row) for k,row in rows.items()})
    P["controls"]()
    return dict(inputs=inputs,arms=arms,records=records)


def verify(data):
    arms=data["arms"]
    assert arms["without"]["rows"]==arms["v34"]["rows"]
    assert arms["sticky"]["losses"] and arms["v35"]["gains"]
    assert not any(arms["v35"][k] for k in ("losses","new_faults","protected","more","contact_changes","changed_ambiguous"))
    def row(arm,key):
        return data["records"][arms[arm]["rows"][key]]
    assert {problem for k in arms["sticky"]["losses"] for problem in row("sticky",k)["failures"]}=={
            "lost purchase","forbidden checkout"}
    for arm in ("v34","v35"):
        assert arms[arm]["orders"]==arms["v34"]["orders"]
        assert set(arms[arm]["wrong_edits"])<=set(arms[arm]["prohibited"])
        assert all(not row(arm,k)["failures"] for k in arms[arm]["rows"] if k.startswith(("basic/","prefix/")))
    for exit_ in ("direct","finish"):
        for label in ("two","three","delivered"):
            for bound,strict in (("less than",True),("at most",False)):
                key=f"{label}/replace/2060/{bound}/2089/{exit_}"
                trace=row("v35",key)
                assert trace["states"]["reader1"]["condition"] is None
                assert trace["states"]["accepted"]["condition"]==(2060,False)
                assert trace["states"]["last"]["condition"]==(2089,strict)
                assert trace["public"]["paid"]==(0 if strict else 2089)
                assert trace["public"]["old_total"]==2125 and trace["public"]["total"]==2089
            assert not row("v35",label+"/stop/"+exit_)["public"]["cart"]
            assert row("v35",label+"/hold/"+exit_)["public"]["cart"]==PAIR


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    data=main()
    verify(data)
    print(json.dumps(data,indent=1))
