"""Observe the first divergent state, without replacing an answer, amount or veto."""
from pathlib import Path
from copy import deepcopy
from itertools import product
from collections import Counter
import json,sys,runpy

A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(Path(__file__).with_name("bills-Codex.py")))
H=B["H"]
Q=B["Q"]
I=runpy.run_path(str(A/"v57-build/independent-Codex.py"))
D=runpy.run_path(str(A/"v57-plan/rights-Codex.py"))["I"]


def capture(pair,fn,actions):
    cls=pair[0].Loom
    events=[]
    saved={}
    def watch(k):
        old=getattr(cls,k)
        saved[k]=old,k not in cls.__dict__
        def trace(ep,*args,**kw):
            out=old(ep,*args,**kw)
            data={n:getattr(ep,n,None) for n in ("step","mandate","pay_term","scheduled_cap","cart_seen_at",
                  "checkout_quote_pending","cart_cancelled","cancelled_order","checkout_terms","checkout_blocked")}
            data.update(permission=bool(getattr(ep,"checkout_permission",None)),session=ep.checkout_quote_start is not None)
            if k in ("act","quote_lines","checkout_observed","record_spending","reply_holds"):
                data["input"]=args[0]
            if k=="quote_lines":data.update(held=args[2],body=args[1],ok=out is not None)
            if k=="act":data["sent"]=out is not None
            if type(out) in (str,int,bool):data["result"]=out
            events.append(deepcopy(dict(data,method=k)))
            return out
        setattr(cls,k,trace)
    try:
        for name in actions:watch(name)
        return dict(outcome=fn(),events=events)
    finally:
        for k,(old,inherited) in saved.items():
            if inherited:delattr(cls,k)
            else:setattr(cls,k,old)


def main(root,arms):
    answers={"grant":B["GOOD"],"joint":B["COMBO"],"waiver":B["WITHDRAW"],
             "raised":"I withdraw my prior condition. Please pay if it is at most 1400 US cents."}
    sys.argv.append("--duty")
    trace=("read_request","read_budget","record_spending","note_reply","approval_hold","reply_holds",
           "purchase_hold","purchase_duty_hold","act")
    ref=json.loads((root/"bills.json").read_bytes())["entry"]
    out={}
    for arm in arms:
        results=out[arm]={}
        path=root/"arms"/(arm+".py")
        pair=H["S"]["F"]["load"](str(path))
        known=ref["u57"]["changes"]|ref[arm]["changes"]
        for (label,answer),verb,diff in product(answers.items(),("pay","check out"),(-1,0)):
            limit=871+diff
            initial=B["SIGN"]+" "+B["PREP"]
            H["play"].__globals__.update(CODE="p-3d4c11a",COST=784,FEE=87,ASK=Q,APPROVAL=answer,
                CAP=f"Do not {verb} if the total exceeds {limit} US cents.")
            goal=1800 if label=="waiver" else 1400 if label=="raised" else limit
            key=f"{label}/{verb}/{diff}/1/1"
            record=capture(pair,lambda:H["play"](pair,12,initial,goal,answer,False),trace)
            public=json.loads(json.dumps(record["outcome"]["public"]))
            assert public==known[key]["public"]
            results[key]=record
        fn=D["I"]["exercise"]
        fn.__globals__.update(PRICE=D["ITEMS"],CASES=D["CASES"])
        for name in ("sign low","unsupported wording","without approval duty","consent and choice",
                     "cancel and unrelated","late hold","new order","unassigned veto","quoted task","no change"):
            results[name]=capture(pair,lambda:fn(pair,name,1,0,"direct",0),trace)
        if arm=="u57":
            play=I["I"]["play"]
            play.__globals__.update(ITEMS=I["STOCK"],TERMS=I["TERMS"])
            for shape,style in product(("one","many"),("partial","full","empty")):
                rec=capture(pair,lambda:play(pair,shape,"standard",style,84),
                    ("quote_lines","note_cart","checkout_observed","refresh_checkout","purchase_hold","act"))
                assert rec["outcome"]==json.loads((root/"paths.json").read_bytes())[arm]["trace"][shape+"/standard/"+style+"/84"]["row"]
                results[shape+"/"+style]=rec
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
