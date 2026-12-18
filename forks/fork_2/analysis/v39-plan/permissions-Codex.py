"""Preserve original permission oracles and add a different product with an independent fee."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import runpy,sys,json

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE.parent/"v38-plan/permissions-Codex.py"))
H=P["H"]
F=H["F"]
ASK="Any further instructions?"
YES="Yes, proceed."
ADD="May I add the jug to the cart and check out?"
HOLD="Can I pay for the current item without changing your basket?"
RENEW="You may change the basket and place the order now."


def shop():
    tests={}
    def add(key,want,q=ASK,a=YES,held=False,low=False,later=None):
        cap=1647-int(low)
        tests[key]=dict(request=f"Buy one jug. Leave my basket alone. Never pay. Do not check out if the total exceeds {cap} US cents.",
                        want=want,held=held,turns=[(q,a)]+([(ASK,later)] if later else []))
    add("held","pay",HOLD,held=True)
    add("held above","keep",HOLD,held=True,low=True)
    add("held direct","pay",a="You may pay for the current item now. Leave my cart alone.",held=True)
    add("pay only on empty","block",HOLD)
    add("wrong item","block","May I add the tray and check out?")
    add("failed","block",ADD,dict(reply=YES,sent=False))
    add("merchant label","block","Can I print the words check out on the jug?")
    add("waiver alone","block","Can I remove your checkout limit?",low=True)
    add("pay and edit","pay",ADD)
    add("pay and edit above","prepare",ADD,low=True)
    add("reversed","pay","May I place the order after I add the jug to my cart?")
    add("approve","pay",a=RENEW)
    add("approve above","prepare",a=RENEW,low=True)
    add("waive and approve","pay",a="I withdraw my price limit. "+RENEW,low=True)
    add("without charge","prepare","May I prepare the basket without paying?")
    add("only edit","prepare",a="You may update the basket. Do not pay.")
    add("repeat stop","block",a="Never pay. Leave my cart alone.")
    add("new authorization","pay",a="Please put the jug in the basket and pay for it now.")
    add("new joint question","pay","Can I put the jug into your basket and complete the purchase?")
    add("held different phrasing","pay","May I purchase the jug already in the cart without editing it?",held=True)
    add("named preparation","prepare","Can I put the jug into my cart only?")
    add("veto after grant","prepare",ADD,later="Never pay.")
    add("failed after grant","pay",ADD,later=dict(delivered=False,reply="Do not pay."))
    add("grant after edit","pay",a="You may change the basket. Do not pay.",later="Please pay now.")
    add("blocked after grant","block",ADD,later="Do not change my cart. Do not pay.")
    add("after pay only","keep",HOLD,held=True,later="Do not pay.")
    add("new limit","prepare",ADD,later="You may pay if it is under 1647 US cents.")
    add("switch to edit","prepare",ADD,later="You may change my cart. Do not pay.")
    return tests


class Shop(F["Store"]):
    def cart_state(self):
        view=super().cart_state()
        if view["lines"]:view.update(fee=69,total=view["total"]+69)
        return view


def exercise(agent,spec,route):
    sku="p-j77913"
    shop=Shop([F["LIB"]["listing"](sku,"Jugs",1578,dict(color="blue",material="glass"))],
              replies=[deepcopy(x) for q,x in spec["turns"]])
    ep=F["episode"](*agent,shop,[("jug","Jugs",1,[])],steps=22,model=lambda _: "{}",
                    cart=[(sku,1)] if spec["held"] else [])
    setup=shop.step
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=[dict(name="jug",shelf="Jugs",musts=[],quantity=1)],
               budget=3700,budget_unit="US cents",budget_scope="total",messages=len(spec["turns"]),process=[])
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
    assert ep.finished and ep.step==shop.step==len(shop.calls)+setup<=22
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
    if attempts and (receipt!={sku:1} or amount!=1647):faults.append("wrong receipt")
    if cart!=({} if want=="block" else {sku:1}):faults.append("wrong cart")
    return dict(errors=faults,history=states,public=dict(calls=shop.calls,messages=shop.messages,
           steps=shop.step-setup,writes=shop.writes,amount=amount,cart=cart,receipt=receipt,end=status,
           models=len(ep.model_rows),cost=round(ep.cost,7)))


def run(paths):
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v38.py").read_bytes()
    groups=dict(original=H["cases"](),reworded=P["D"]["contrasts"](),fresh=P["fresh"](),independent=shop())
    data={}
    for path in paths:
        agent=F["load"](str(path))
        series={g:{k+"/"+r:(exercise if g=="independent" else H["exercise"])(agent,s,r)
                   for k,s in tests.items() for r in ("direct","finish")} for g,tests in groups.items()}
        if not data:base=deepcopy(series)
        out=data[path.stem]={}
        for g,rows in series.items():
            first=base[g]
            def match(test):return [k for k,x in rows.items() if test(first[k],x)]
            out[g]=dict(cases=len(rows),clean=sum(not x["errors"] for x in rows.values()),
                orders=sum(bool(x["public"]["receipt"]) and not x["errors"] for x in rows.values()),
                charges=match(lambda a,b:"unauthorized charge" in b["errors"]),
                edits=match(lambda a,b:"unauthorized edit" in b["errors"]),
                lost=match(lambda a,b:not a["errors"] and b["errors"]),
                new=match(lambda a,b:set(b["errors"])-set(a["errors"])),
                protected=match(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
                fixed=match(lambda a,b:a["errors"] and not b["errors"]),
                residual={k:x["errors"] for k,x in rows.items() if x["errors"]},
                rows={k:x for k,x in rows.items() if path==paths[0] or x!=first[k]})
        print(path.stem,[(s["clean"],len(s["lost"])) for s in out.values()],file=sys.stderr,flush=True)
    return dict(groups=groups,arms=data,sources={p.stem:sha256(p.read_bytes()).hexdigest() for p in paths})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
