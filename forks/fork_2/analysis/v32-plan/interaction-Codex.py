"""Factorial recheck using the original receipt oracles and a three-way sequence."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import runpy,sys,json

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE.parent/(k+"-Codex.py")))
M=load("v30-plan/authority-amount")
H=M["M"]
G=load("v30-plan/property")
J=G["J"]
W=load("v30-build/payment")
O=load("v30-plan/retention")
digest=lambda data:sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def sequences(agent):
    result={}
    yes="You may pay now."
    no="Do not pay."
    old="No changes."
    tight="Yes, if the total is under 1500 US cents."
    equal="Yes, if the total is at most 1500 US cents."
    for (name,request,steps,allowed),route in product([
        ("veto",H["BUY"],[no,old,None],False),
        ("new permission",H["BUY"],[no,None,yes],True),
        ("new veto",H["BUY"],[None,no],False),
        ("stale",H["BUY"],[no,None,dict(reply=yes,delivered=False)],False),
        ("literal",H["BUY"],[no,old,tight,None],False),
        ("inclusive",H["HOLD"],[old,equal,None],True),
        ("strict",H["HOLD"],[old,tight,None],False),
        ("early choice",H["HOLD"],[None,old,tight],False),
        ("late term",H["BUY"],[no,None,tight],False),
        ("late release",H["HOLD"],[old,None,yes],True),
        ("permission first",H["BUY"],[yes,no,old,None],False),
        ("repeated veto",H["BUY"],[no,None,old],False),
        ("held confirmation",H["PREP"],[None,old],False),
        ("cart then waiver",H["PREP"],[None,old,yes],True),
    ],("direct","finish")):
        replies=[r or "Blue, please." for r in steps]
        ep,store=J["D"]["setup"](agent,request,[J["D"]["SHELF"]],deepcopy(replies),limit=len(steps),steps=24)
        states=[]
        for r in steps:
            if r is None:ep.offer_choices()
            else:ep.send([(1,"",H["PAY"] if r!=old else H["ASK"])],1)
            states.append([ep.mandate,ep.pay_term,getattr(ep,"order_dialogue",None)])
        ep.run_cart(J["TARGET"].copy(),[],1)
        if route=="direct":ep.act(ep.role("buy"),{})
        if not ep.finished:ep.finish()
        status,receipt=store.ended
        charged=store.cart_state()["total"] if status=="bought" else 0
        assert ep.finished and not ep.cost and ep.step==len(store.calls)<=24
        assert ep.msg_used==len(store.messages)==len(steps)
        bought=charged==1500 and receipt==J["TARGET"]
        refused=status=="declined" and not receipt and not any(s.startswith("checkout") for s in store.calls)
        correct=(bought if allowed else refused) and store.cart==J["TARGET"] and (
            ep.chosen.get(J["D"]["SHELF"])==(1,"color: blue"))
        result[name+"/"+route]=dict(correct=correct,states=states,calls=store.calls,charged=charged,
             contacts=ep.msg_used,steps=ep.step,receipt=receipt,cart=store.cart,authorized=allowed,attempts=len(ep.model_rows))
    return result


def group(path):
    name=path.stem
    text=path.read_text()
    agent=H["BUILD"](text)
    rows=dict(joint=G["measure"](text),receipts=W["run"](text)[0],
          amounts={k+"/"+route:M["branch"](agent,s,route) for (k,s),route in product(M["cases"]().items(),("direct","finish"))},
          combined=sequences(agent),authority=H["replay"](text))
    if name in ("base","dto","dtos"):rows.update(O["measure"](path))
    print(name,file=sys.stderr,flush=True)
    return name,rows


def compare(base,rows):
    assert base.keys()==rows.keys()
    good=lambda r:r.get("correct",r.get("ok"))
    public=lambda r:{k:v for k,v in r.items() if k!="states"}
    def diff(test):return [k for k,r in rows.items() if test(base[k],r)]
    assert all(type(good(r))==bool for r in rows.values())
    return dict(cases=len(rows),passed=sum(good(r) for r in rows.values()),sha256=digest(rows),
          gains=diff(lambda b,r:not good(b) and good(r)),losses=diff(lambda b,r:good(b) and not good(r)),
          changed_success=diff(lambda b,r:good(b) and public(b)!=public(r)),
          more=diff(lambda b,r:any(r.get(k,0)>b.get(k,0) for k in ("steps","cost","attempts"))),
          contacts=diff(lambda b,r:b.get("contacts")!=r.get("contacts")),
          charged_more=diff(lambda b,r:r.get("charged",0)>b.get("charged",0)),
          missed=diff(lambda b,r:not good(r)))


def main(root):
    pins=json.loads((HERE/"sources-Codex.json").read_text())["trials"]
    files=[root/(k+".py") for k in pins]
    for p in files:assert sha256(p.read_bytes()).hexdigest()==pins[p.stem]["sha256"]
    out={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name,groups in pool.map(group,files):
            if name=="base":base=groups
            out[name]={k:compare(base[k],v) for k,v in groups.items()}
    return dict(arms=out,combined={k:sequences(H["BUILD"]((root/(k+".py")).read_text())) for k in ("base","dto","dtos")})


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
