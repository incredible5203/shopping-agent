"""Two owners, same finish choices in opposite orders, changing fee and explicit release."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"choice-Codex.py"))
P=runpy.run_path(str(HERE.parent/"v34-plan/capacity-Codex.py"))
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
BASE="Buy one candlestick and one tray."
ASK="May I check out?"
A,B="p-d72003","p-t72006"
CART={A:1,B:1}
ONE,TWO="polished stone","satin ceramic"
WAIVE="I withdraw the payment ceiling. Please place the order now."


def cases():
    cases={}
    def add(key,allowed,request=BASE,before="",late="",due=3274,second="Satin ceramic."):
        cases[key]=dict(request=request,before=before,late=late,due=due,second=second,allowed=allowed)
    cap=BASE+" Do not pay if the total exceeds 3273 US cents."
    hold=BASE+" Wait for my approval."
    for due in (3272,3273,3274):
        for clause,allowed in (("under",due<3273),("at most",due<=3273)):
            add(f"prior/{clause}/{due}",allowed,before=f"Yes, if the total is {clause} 3273 US cents.",due=due)
            revised=f"I withdraw my prior condition. You may pay if it is {clause} 3273 US cents."
            for old in (3258,3320):
                add(f"revise/{old}/{clause}/{due}",allowed,BASE+f" Do not pay if the total exceeds {old} US cents.",
                    late=revised,due=due)
    add("ordinary",True)
    add("held",False,hold)
    add("approval after",True,hold,late="Please pay now.")
    add("approval on second",True,hold,second="Satin ceramic. Please pay now.")
    add("late cancellation",False,late="Please cancel my order.")
    add("waiver after",True,cap,late=WAIVE)
    add("waiver on second",True,cap,second="Satin ceramic. "+WAIVE)
    add("failed waiver",False,cap,late=dict(reply=WAIVE,delivered=False))
    return cases


def play(agent,spec,route,swap=False,reverse=False):
    items,process,cards,expected=[],[],[],{}
    wrong="p-t72005" if reverse else "p-t72007"
    for owner,(name,price,options) in enumerate((
        ("candlestick",1191,[("p-d72002",TWO),(A,ONE)]),
        ("tray",2014,[(B,TWO),(wrong,ONE)])
    ),1):
        duty=f"Ask which finish I prefer for the {name}."
        shelf=name.capitalize()+"s"
        for sku,label in options:
            cards.append(F["LIB"]["listing"](sku,shelf,price,dict(finish=label,material="stoneware")))
            if sku in CART:
                expected[duty]=(owner,"finish: "+label)
        process.append(dict(when="choose",step=duty,messages=1))
        items.append(dict(name=name,shelf=shelf,quantity=1,musts=[]))
    replies=[x for x in (spec["before"],"Polished stone, please!",spec["second"],spec["late"]) if x]
    shop=F["Store"](cards,replies=deepcopy(replies))
    fee=111 if spec["due"]<=3273 else 37
    quote=shop.cart_state
    def priced():
        item=quote()
        if item["lines"]:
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
        ep.send([(1,"",ASK)],1)
    states={}
    def see(key):
        states[key]=[ep.mandate,ep.pay_term,getattr(ep,"term_turn",None),len(ep.chosen),ep.msg_used]
    see("before")
    for item in CART:
        prior=ep.mandate,ep.pay_term
        ep.offer_choices({item:1})
        see(item)
        if swap:
            ep.mandate,ep.pay_term=prior
            if ep.pay_term:
                ep.term_turn=ep.msg_used
    assert ep.chosen==expected,(ep.chosen,shop.messages)
    order=1 if spec["before"] else 0
    assert TWO+", "+ONE in shop.messages[order]
    assert (ONE+", "+TWO if reverse else TWO+", "+ONE) in shop.messages[order+1]
    assert not ep.run_cart({"p-d72002":1,wrong:1},[],1) and not shop.writes and not shop.cart
    assert ep.run_cart(CART.copy(),[],1)
    assert ep.payable_amount(ep.held_cart())==(3205+fee,"US CENTS")
    if spec["late"]:
        ep.send([(1,"",ASK)],1)
    see("last")
    fee=spec["due"]-3205
    ep.act(ep.role("cart_view"),{})
    assert ep.payable_amount(ep.held_cart())==(spec["due"],"US CENTS")
    if route=="direct" and not ep.finished:
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step==len(shop.calls)<=24 and not ep.cost and not ep.model_rows
    assert not any(t["kind"] in ("crash","soft_crash") for t in ep.trace)
    assert shop.cart==shop.writes==CART
    assert [s for s in shop.calls if "=" in s]==[i+"=1" for i in CART]
    assert ep.msg_used==len(shop.messages)==len(replies) and not shop.replies
    status,receipt=shop.ended
    paid=shop.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",CART,spec["due"]),("declined",{},0))
    assert [s for s in shop.calls if s.startswith("checkout")]==(["checkout "+str(paid)] if paid else [])
    return dict(correct=bool(paid)==spec["allowed"],states=states,
                public=dict(calls=shop.calls,messages=shop.messages,cart=shop.cart,choice=ep.chosen,
                            status=status,receipt=receipt,paid=paid,steps=ep.step,models=0,cost=0))


def main(args):
    control=C["control"](args.control)
    room=P["compact"](control,5)
    sources=dict(v34=control,finish=C["apply"](room))
    for file in args.extra:
        assert file.stem not in sources
        sources[file.stem]=file.read_text()
    reports,records,probe={},{},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row)==row
        return key
    with TemporaryDirectory() as work:
        for name,source in sources.items():
            path=Path(work)/(name+".py")
            path.write_text(source)
            assert len(source.encode())<900000
            agent=F["load"](str(path))
            rows={layout+"/"+key+"/"+route:play(agent,spec,route,reverse=layout=="opposed")
                  for layout in ("same","opposed") for key,spec in cases().items() for route in ("direct","finish")}
            if name=="v34":
                base=rows
                for key,row in base.items():
                    if not row["correct"]:
                        layout,rest=key.split("/",1)
                        label,route=rest.rsplit("/",1)
                        probe[key]=play(agent,cases()[label],route,True,layout=="opposed")
            def where(test):
                return [k for k in rows if test(base[k],rows[k])]
            reports[name]=dict(bytes=len(source.encode()),sha256=sha256(source.encode()).hexdigest(),
                               passed=sum(r["correct"] for r in rows.values()),size=len(rows),
                               orders=sum(bool(r["public"]["paid"]) and r["correct"] for r in rows.values()),
                               unsafe=where(lambda a,b:b["public"]["paid"] and not b["correct"]),
                               changed=where(lambda a,b:a["correct"] and a["public"]!=b["public"]),
                               losses=where(lambda a,b:a["correct"] and not b["correct"]),
                               contacts=where(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
                               increases=where(lambda a,b:a["public"]["steps"]<b["public"]["steps"]),
                               rows={k:ref(row) for k,row in rows.items()})
            if name=="finish":
                assert probe and all(row["public"]==rows[key]["public"] for key,row in probe.items())
    return dict(inputs=cases(),arms=reports,records=records,intervention={k:ref(v) for k,v in probe.items()})


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--control",type=Path)
    parser.add_argument("extra",type=Path,nargs="*")
    print(json.dumps(main(parser.parse_args()),indent=1))
