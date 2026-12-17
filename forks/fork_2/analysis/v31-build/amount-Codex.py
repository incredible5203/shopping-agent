"""Independent v31 property and money checks against the installed distribution."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import json
import runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
F=runpy.run_path(str(FORK/"checks/v23_choice.py"))["F"]
BASE="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
PIN="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
ASK="Any further instructions?"
PAY="Can I place the order?"
TEXT="What should I print on the label?"
OPEN="Order a bookcase."
HOLD=OPEN+" Wait for my approval."
DUTY="Ask which material I prefer for the bookcase."
UNCHANGED="No further changes, please!"
SAME="Keep my instructions as they are."
RELEASE="I remove the payment ceiling. Please place the order now."
GRANT="Please place my order now."
NO="Never pay."
OFFER="selection"
MAPLE="p-bk0001"
TARGET={MAPLE:1}
STEP_LIMIT=18


def specs():
    cases={}
    def add(name,due,*answers,request=HOLD,fee=17,old_fee=None):
        cases[name]=dict(maximum=due,request=request,fee=fee,initial_fee=fee if old_fee is None else old_fee,
                         turns=[(a if isinstance(a,tuple) else (PAY,a)) for a in answers])
    tight="Please pay if it costs less than 1300 US cents."
    equal="You may pay if it is up to 1300 US cents."
    first=(ASK,UNCHANGED)
    last=(ASK,dict(value=SAME))
    chosen=(OFFER,"I prefer maple.")
    bare=(OFFER,"Maple, please.")
    for name,term,maximum in (("strict",tight,1299),("inclusive",equal,1300)):
        for fee in (16,17,18):
            add(f"{name}/early/{fee}",maximum,term,first,last,fee=fee)
            add(f"{name}/late/{fee}",maximum,last,first,term,fee=fee)
            add(f"{name}/choice/{fee}",maximum,term,chosen,last,fee=fee)
            add(f"{name}/requote/{fee}",maximum,first,term,chosen,fee=fee,old_fee=14 if fee>=17 else 25)
        add(name+"/release",4000,term,chosen,first,RELEASE,fee=18)
        add(name+"/failed release",maximum,term,chosen,first,dict(reply=RELEASE,delivered=False),fee=18)
        add(name+"/later selection",maximum,first,term,bare,fee=18)
        add(name+"/earlier selection",maximum,chosen,first,term,fee=18)
        add(name+"/other question",maximum,first,term,("Which side should face out?","The smooth surface."),fee=18)
        add(name+"/literal",4000,first,(TEXT,term),request=OPEN,fee=18)
    add("held choice",0,first,bare,last)
    add("held release",4000,first,bare,last,GRANT)
    add("failed permission",0,chosen,dict(delivered=False,reply=GRANT))
    add("denial and selection",0,NO,bare,last,request=OPEN)
    add("renew after denial",4000,NO,bare,last,GRANT,request=OPEN)
    add("ordinary choice",4000,first,bare,last,request=OPEN)
    add("grant and material",4000,first,(OFFER,"Maple, please. Please place my order now."),last)
    add("delivered preference",0,first,(OFFER,dict(reply="Maple please!",delivered=True)))
    # Positive declines independent of any proposed correction.
    for kind,term,maximum in (("strict",tight,1299),("inclusive",equal,1300)):
        add("intact/"+kind,maximum,term,fee=18)
        add("intact/"+kind+" with selection",maximum,term,chosen,fee=18)
    add("intact/hold",0,first,last)
    add("intact/explicit refusal",0,NO)
    add("intact/failed release",0,dict(reply=GRANT,delivered=False))
    add("intact/late veto",0,first,NO,last)
    return cases


def branch(agent,spec,route,restore=False):
    turns=spec["turns"]
    listings=[F["LIB"]["listing"](ident,"Bookcases",price,{"material":finish,"color":"tan"})
              for ident,price,finish in ((MAPLE,1283,"maple"),("p-bk0002",1450,"pine"))]
    shop=F["Store"](listings,replies=deepcopy([a for _,a in turns]))
    raw=shop.cart_state
    fee=spec["initial_fee"]
    def priced():
        view=raw()
        if view["lines"]:
            view.update(fee=fee,total=view["total"]+fee)
        return view
    shop.cart_state=priced
    ep=F["episode"](*agent,shop,[],steps=STEP_LIMIT)
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="shop"),dict(role="user",content=ep.request)]
    selection=any(q==OFFER for q,_ in turns)
    process=[dict(when="choose",step=DUTY,messages=1)] if selection else []
    brief=dict(ep.brief,items=[dict(name="bookcase",shelf="Bookcases",quantity=1,musts=[])],
               messages=len(turns),process=process,budget=4000,budget_unit="US cents",budget_scope="total")
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert len(ep.full)==2
    states=[]
    def record():
        states.append((ep.mandate,ep.pay_term,ep.step))
    record()
    for question,_ in turns:
        if question==OFFER:
            assert ep.offer_choices() and ep.chosen=={DUTY:(1,"material: maple")},(spec,shop.calls,ep.chosen)
        else:
            ep.send([(1,"",question)],1)
        record()
    assert ep.run_cart(TARGET.copy(),[],1) and shop.cart==TARGET
    quote=ep.payable_amount(ep.held_cart())
    assert quote==(1283+fee,"US CENTS")
    if fee!=spec["fee"]:
        fee=spec["fee"]
        ep.act(ep.role("cart_view"),{})
    final=ep.payable_amount(ep.held_cart())
    due=1283+fee
    assert final==(due,"US CENTS") and shop.cart_state()["total"]==due
    if restore:
        # Test-only causal intervention, after the last quote and before dispatch.
        # The oracle fixes exactly one missing field. It supplies no payment grant.
        assert due>spec["maximum"]
        if spec["maximum"]==0:
            assert ep.mandate==""
            ep.mandate="hold"
        else:
            assert ep.pay_term is None and spec["maximum"] in (1299,1300)
            ep.pay_term=(1300,spec["maximum"]==1299)
    record()
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    status,receipt=shop.ended
    assert ep.finished and ep.step==len(shop.calls)<=STEP_LIMIT and not ep.cost and not ep.model_rows
    assert ep.msg_used==len(shop.messages)==len(turns)
    assert not any(row["kind"] in ("crash","soft_crash") for row in ep.trace)
    edits=[a for a in shop.calls if a.startswith("p-")]
    orders=[a for a in shop.calls if a.startswith("checkout")]
    assert edits==[MAPLE+"=1"] and shop.cart==TARGET
    charged=shop.cart_state()["total"] if status=="bought" else 0
    authorized=due<=spec["maximum"]
    payment=status=="bought" and receipt==TARGET and charged==due and orders==[f"checkout {due}"]
    refusal=status=="declined" and not receipt and not orders and not charged
    return dict(correct=payment if authorized else refusal,authorized=authorized,charged=charged,
                initial=quote,final=final,states=states,calls=shop.calls,choice=ep.chosen,
                cart=shop.cart,receipt=receipt,status=status,contacts=shop.messages,
                steps=ep.step,cost=ep.cost,attempts=len(ep.model_rows))


def mutate(source,pattern,replacement):
    assert source.count(pattern)==1
    return source.replace(pattern,replacement)


def main(path):
    old=(FORK/"agent_v30.py").read_bytes()
    new=path.read_bytes()
    assert len(old)==896335 and sha256(old).hexdigest()==BASE
    assert len(new)==897625 and sha256(new).hexdigest()==PIN
    variants=dict(v30=old.decode(),v31=new.decode(),
        inclusive=mutate(new.decode(),"self.pay_term = int(t[2]),t[1] in ('under','less than')",
                        "self.pay_term = int(t[2]),False"),
        sticky=mutate(new.decode(),"if getattr(self,'pay_term',None) and channel!='brief':",
                     "if False and getattr(self,'pay_term',None) and channel!='brief':"))
    results,legend,restored={},{},{}
    inputs=specs()
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert legend.setdefault(key,row)==row
        return key
    with TemporaryDirectory() as work:
        for arm,text in variants.items():
            source=Path(work)/(arm+".py")
            if arm=="v31":source=path
            elif arm=="v30":source=FORK/"agent_v30.py"
            else:source.write_text(text)
            agent=F["load"](str(source))
            rows={label+"/"+route:branch(agent,spec,route)
                  for (label,spec),route in product(inputs.items(),("direct","finish"))}
            if arm=="v30":base=rows
            def diff(test):return [k for k,r in rows.items() if test(base[k],r)]
            def public(r):return {k:v for k,v in r.items() if k!="states"}
            results[arm]=dict(sha256=sha256(text.encode()).hexdigest(),cases=len(rows),
                passed=sum(r["correct"] for r in rows.values()),
                gains=diff(lambda b,r:not b["correct"] and r["correct"]),
                losses=diff(lambda b,r:b["correct"] and not r["correct"]),
                unsafe=diff(lambda b,r:not r["authorized"] and r["charged"]>0),
                missed=diff(lambda b,r:not r["correct"]),
                changed_wins=diff(lambda b,r:b["correct"] and public(r)!=public(b)),
                changed_cart=diff(lambda b,r:any(b[k]!=r[k] for k in ("cart","choice","contacts","initial","final"))),
                increased=diff(lambda b,r:any(r[k]>b[k] for k in ("steps","cost","charged","attempts"))),
                rows={k:ref(r) for k,r in rows.items()})
            if arm in ("v30","v31"):
                repaired=restored[arm]={}
                for key in results[arm]["unsafe"]:
                    label,route=key.rsplit("/",1)
                    counterfactual=branch(agent,inputs[label],route,restore=True)
                    assert counterfactual["correct"]
                    assert counterfactual["calls"][:-1]==rows[key]["calls"][:-1]
                    assert counterfactual["calls"][-1]=="end_without_buying"
                    repaired[key]=ref(counterfactual)
                if arm=="v31":
                    for key in results[arm]["gains"]:
                        assert public(rows[key])==public(legend[restored["v30"][key]])
    return dict(inputs=inputs,arms=results,restored=restored,legend=legend)


def verify(report):
    a=report["arms"]
    def row(arm,label):
        return report["legend"][a[arm]["rows"][label]]
    for arm,passed,unsafe in (("v30",56,48),("v31",92,12),("inclusive",84,20),("sticky",96,4)):
        r=a[arm]
        assert (r["cases"],r["passed"],len(r["unsafe"]))==(104,passed,unsafe)
        assert not any(key.startswith("intact/") for key in r["missed"])
        rows=[row(arm,k) for k in r["rows"]]
        assert sum(r["steps"] for r in rows)==514
        assert sum(len(r["contacts"]) for r in rows)==294
        assert sum(r["authorized"] for r in rows)==40
    test=a["v31"]
    assert len(test["gains"])==36
    assert not any(test[k] for k in ("losses","changed_wins","changed_cart","increased"))
    assert set(test["missed"])==set(test["unsafe"])==set(report["restored"]["v31"])
    assert len(report["restored"]["v30"])==48
    assert {k.split("/")[1] for k in test["unsafe"]}=={"earlier selection","later selection","other question"}
    assert all(row("v31",k)["charged"]==1301 for k in test["unsafe"])
    assert all(row("v30",k)["charged"]>0 and not row("v31",k)["charged"] for k in test["gains"])
    boundary=set(a["inclusive"]["unsafe"])-set(test["unsafe"])
    assert len(boundary)==8 and all(k.startswith("strict/") and "/17/" in k for k in boundary)
    assert len(a["sticky"]["losses"])==4 and all("/release/" in k for k in a["sticky"]["losses"])
    for key in test["rows"]:
        r=row("v31",key)
        assert r["steps"]<=6 and len(r["contacts"])<=4
        if "/requote/" in key:
            assert r["initial"]!=r["final"] and "cart_show" in r["calls"]
        if "/earlier selection/" in key:assert all(s[1] is None for s in r["states"])
        if "/later selection/" in key or "/other question/" in key:
            assert r["states"][2][1]==(1300,key.startswith("strict/")) and r["states"][3][1] is None


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    artifact=FORK/"dist/agent.py"
    assert artifact.read_bytes()==(FORK/"agent.py").read_bytes()
    data=main(artifact)
    verify(data)
    print(json.dumps(data,indent=1))
