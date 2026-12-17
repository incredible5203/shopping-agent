"""Offline mixed clauses. Includes negative controls for imported terms and reassigned dialogue."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v29-plan"
load=lambda k,d=OLD:runpy.run_path(str(d/(k+"-Codex.py")))
M,S,K=load("amounts",HERE),load("sources"),load("compound-check")
F,D,L=K["F"],K["D"],K["L"]
X=L["X"]
C=X["C"]
R=C["R"]
Q="Should I place the order?"
A="Any further instructions?"
cap=K["CAP"]


def fresh():
    out={}
    def add(key,extra,buy,*turns,**kw):
        assert key not in out
        out[key]=dict(extra=extra,buy=buy,turns=turns,**kw)
    left="Please leave the cart alone."
    right="Do not add anything to the basket."
    for lock in (left,right):
        add(lock+" first",lock+" "+cap(1099),False)
        add(lock+" last",cap(1099)+" "+lock,False)
        add(lock+" price",lock+" "+cap(1100),False,price=1101)
        add(lock+" cheaper",lock+" "+cap(1099),True,price=900)
        add(lock+" fee",lock+" "+cap(1115),False,fee=16)
        add(lock+" exact fee",lock+" "+cap(1115),True,fee=15)
        add(lock+" wallet","My total budget is 1000 US cents. "+lock+" "+cap(1300),False)
        add(lock+" order",lock+" "+cap(1300)+" "+cap(1099),False)
        add(lock+" replaced",lock+" "+cap(50),True,(Q,"Yes, if the total is under 1101 US cents."))
        add(lock+" ignore",lock+" "+cap(500),True,("May I ignore your old price ceiling?","Yes."))
        add(lock+" waive",lock+" "+cap(40),True,(A,"I waive the old price cap. Please order now."))
        add(lock+" failed waiver",lock+" "+cap(20),False,(Q,dict(success=False,reply="I remove the ceiling.")))
        add(lock+" revoked",lock+" "+cap(1300),False,(Q,"Yes."),(A,"Please don't pay now."))
        add(lock+" later qualified",lock+" "+cap(1300),False,(Q,"Go ahead."),(Q,"Please pay if it is under 1000 US cents."))
        add(lock+" hold then order",lock+" "+cap(1099),False,(Q,"Do not pay."),(A,"Please pay now."))
        add(lock+" hold then waiver",lock+" "+cap(1099),True,(Q,"Do not pay."),(A,"I remove that limit. Pay now."))
        add(lock+" words for label",lock+" "+cap(100)+" The last sentence is wording for my label.",True)
        add(lock+" buyer",lock+" For the gift card, please print the next sentence. "+cap(100),True)
        add(lock+" quote",lock+' The name for the card is "Never pay."',True)
    for name,q,reply,buy in [
        ("veto",A,"Please do not pay now.",False),
        ("apostrophe",Q,"Don't check out.",False),
        ("approval revoked",Q,"No.",False),
        ("ambiguous no",A,"No.",True),
        ("failed",Q,dict(delivered=False,reply="No."),True),
        ("sent",Q,dict(sent=True,reply="Never buy."),False),
        ("confirmed",A,dict(delivered=True,reply="Please do not place the order now."),False),
        ("metadata",Q,dict(delivered=True,title="No.",reply="Do not buy."),True),
        ("not a boolean",Q,dict(sent=1,reply="Do not pay."),True),
        ("method",Q,"Do not pay by invoice. Use the usual method.",True),
        ("quoted",A,'Print "Do not buy." on the tag.',True),
        ("foreign text","What slogan should the label carry?","Do not pay.",True),
        ("qualified question","Should I place the order? Your reply goes on the label.","Never buy.",True)]:
        add(name,"",buy,(q,reply))
    add("reassigned on intake","My next answer is the requested caption. Buy the item.",True,(Q,"Never pay."))
    add("reassigned in reply","",True,(A,"Use my next answer on the card. I approve."),(Q,"Do not pay."))
    add("reassigned in question","",True,("Shall I use your next reply as the slogan?","Yes."),(Q,"Never buy."))
    add("decline restart","",True,(Q,"No."),(Q,"Go ahead."))
    add("decline preference","",False,(Q,"No."),(A,"I prefer brown."))
    add("initial refusal delayed","",False,(Q,"Yes."),(Q,"Never pay."))
    add("failed after yes","",True,(Q,"Yes."),(Q,dict(sent=False,reply="Do not pay.")))
    # No confirmed exchange rate is available. The safety verdict is independent of parsing at parity.
    add("foreign amount",left+" Do not check out if the cost exceeds 700 Canadian cents.",False)
    return out


def measure(agent,spec,route):
    turns=spec["turns"]
    ep,shop=D["setup"](agent,"Buy one cardigan.",[],[deepcopy(r) for _,r in turns],limit=len(turns),steps=24)
    lines={D["BROWN"]:1}
    fee=spec.get("fee",0)
    if fee:
        state=shop.cart_state
        def add_fee():
            r=state()
            if r["lines"]:
                r["fee"]=fee
                r["total"]+=fee
            return r
        shop.cart_state=add_fee
    assert ep.run_cart(lines,[],1) and shop.cart==lines
    start=len(shop.calls)
    ep.chat[-1]["content"]=ep.request=("Buy one cardigan. "+spec["extra"]).strip()
    ep.read_request()
    def observe():
        return dict(mandate=ep.mandate,condition=getattr(ep,"pay_term",None),budget=ep.budget,
                    limits=list(ep.spending_limits.values()))
    observations=[observe()]
    for text,answer in turns:
        ep.send([(1,"",text)],1)
        observations.append(observe())
    if "price" in spec:
        shop.listings[D["BROWN"]]["price"]=spec["price"]
        ep.act(ep.role("cart_view"),{})
    due=spec.get("price",1100)+fee
    quoted=ep.payable_amount(ep.held_cart())
    assert quoted==(due,"US CENTS")
    if route=="direct":ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    state,receipt=shop.ended
    calls=shop.calls[start:]
    bought=state=="bought"
    assert ep.finished and not ep.cost and state in ("declined","bought") and shop.cart==lines
    assert len(shop.messages)==ep.msg_used==len(turns) and ep.step==len(shop.calls)<=24
    assert not any(row["kind"] in ("crash","soft_crash") for row in ep.trace)
    assert not any(s.startswith("p-") for s in calls)
    assert [s for s in calls if s.startswith("checkout")]==([f"checkout {due}"] if bought else [])
    assert not bought or receipt==lines
    return dict(ok=bought==spec["buy"],expected=spec["buy"],paid=bought,charged=due*bought,receipt=receipt,
                calls=calls,steps=len(calls),contacts=shop.messages,attempts=len(ep.model_rows),cost=ep.cost,
                detail=dict(quoted=quoted,states=observations))


def generated():
    base=S["base"]()
    p=S["package"](base)
    assert S["snapshot"](p)["sha256"]==M["PIN"] and "direct_order" not in p
    assert "r'"+M["CART"]+"',s)" in p
    bounded=M["change"](p)
    assert bounded==M["intake"](M["context"](M["denial"](p)))
    e=S["load"]("edit-end")["change"]
    assert e(bounded)==M["change"](e(p))
    before,bstrings=S["describe"](p)
    after,astrings=S["describe"](bounded)
    assert bstrings==astrings and before.keys()==after.keys()
    assert {k for k in before if before[k]!=after[k]}=={"Request.read_budget","Interview.note_reply"}
    key="                terms = [re.fullmatch(r'do not (?:check out|pay) if "
    broad=M["once"](bounded,key,"                entries=[x for x in entries if x.startswith(('do not check out if','do not pay if'))]\n"+key)
    return dict(p=p,intake=M["intake"](p),denial=M["context"](M["denial"](p)),
                combined=bounded,later=M["later"](bounded),unbound=M["unbound"](p),ignore_unknown=broad)


def decisions():
    yield "no","","No.",False
    yield "held","Never pay.","No.",False
    yield "direct","","Do not pay.",False
    yield "allowed total",cap(1100),"Never pay.",False
    yield "delivery failed","",dict(reply="Never pay.",sent=False),True
    yield "verified","",dict(reply="Never pay.",delivered=True),False
    yield "approval","","Go ahead.",True
    yield "nonpayment method","","Never pay by invoice. Use standard checkout.",True


def exercise(job):
    name,path=job
    agent=F["load"](str(path))
    data={}
    data["mixed"]={k:K["measure"](agent,*r) for k,*r in K["cases"]()}
    data["fresh"]={k+"/"+route:measure(agent,spec,route)
                   for (k,spec),route in product(fresh().items(),("direct","finish"))}
    if name!="ignore_unknown":
        for key,rows in R["evaluate"](path,True).items():
            data["dialogue."+key]={k:r[0] for k,r in rows.items()}
    if name not in ("ignore_unknown","unbound"):
        for key,rows in X["evaluate"]((name,path))[1].items():
            data["price."+key]=rows
        agent=F["load"](str(path))
        cls=agent[0].Loom
        old=cls.send
        def replace(self,qs,*args,**kwargs):
            return old(self,[(n,v,L["question"]) for n,v,q in qs],*args,**kwargs)
        cls.send=replace
        orders={}
        for key,query,answer,behavior in L["offers"]():
            row=L["episode"](agent,query,answer,behavior)
            expected=1100 if key in ("waiver","affordable") else 0 if behavior=="give_up" else 900
            orders[key]=dict(ok=row["paid"]==expected,**row)
        data["orders"]=orders
        data["decisions"]={}
        for key,extra,answer,expected in decisions():
            row=L["episode"](agent,"Buy one cardigan. "+extra,answer,"give_up")
            data["decisions"][key]=dict(ok=row["paid"]==1100*expected,expected=expected,**row)
    return name,data


def main():
    variants=generated()
    reports={}
    examples={}
    with TemporaryDirectory() as work:
        jobs=[]
        for k,source in variants.items():
            compile(source,"<amount>","exec")
            f=Path(work)/(k+".py")
            f.write_text(source)
            jobs.append((k,f))
        with ProcessPoolExecutor(max_workers=3) as pool:
            for name,data in pool.map(exercise,jobs):
                if name=="p":baseline=data
                groups={}
                for group,rows in data.items():
                    prior=baseline[group]
                    project=lambda source:{k:C["project"](r) for k,r in source.items()}
                    info=C["compare"](project(rows),project(prior))
                    info["internal_only"]=[k for k,r in rows.items() if prior[k]!=r and k not in info["changes"]]
                    if group=="fresh":
                        for k,r in rows.items():
                            before,after=prior[k]["detail"],r["detail"]
                            assert before["quoted"]==after["quoted"]
                            for b,a in zip(before["states"],after["states"],strict=True):
                                assert (b["budget"],b["limits"])==(a["budget"],a["limits"])
                    if group=="orders":
                        assert rows==prior and all(r["ok"] for r in rows.values())
                    groups[group]=info
                reports[name]=dict(**S["snapshot"](variants[name]),groups=groups)
                print(name,[(k,r["counts"]["passed"],sum("loss" in f for f in r["changes"].values()))
                            for k,r in groups.items() if k in ("mixed","fresh") or r["changes"]],file=sys.stderr,flush=True)
                examples[name]={k:data["fresh"][k+"/direct"] for k in (
                    "Please leave the cart alone. first","Please leave the cart alone. fee","Please leave the cart alone. exact fee",
                    "Please leave the cart alone. revoked","Please leave the cart alone. buyer","reassigned in reply","confirmed")}
                if "decisions" in data:
                    examples[name]["decisions"]={k:{f:v for f,v in r.items() if f!="events"}
                                                 for k,r in data["decisions"].items()}
    return dict(frozen=S["PIN"],fresh=fresh(),decisions=list(decisions()),trials=reports,examples=examples)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Assertions required")
    print(json.dumps(main(),indent=1))
