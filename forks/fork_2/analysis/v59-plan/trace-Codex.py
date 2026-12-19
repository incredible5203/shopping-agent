"""Log the first differing state without changing the observation or model response."""
from pathlib import Path
from copy import deepcopy
from itertools import product
from hashlib import sha256
import json,sys,runpy

A=Path("forks/fork_2/analysis")
E=runpy.run_path(str(Path(__file__).with_name("outdoor-Codex.py")))
NAMES=("request_scope","read_budget","read_request","note_reply","reply_holds","gate","approval_hold","refusal_stands",
       "purchase_hold","quiet","decline_now","act","refuse_holds","fill_at_decline")
KEYS=("step","msg_used","mandate","pay_term","scheduled_cap","cart_at","cart_seen_at","held_call","checkout_blocked",
      "checkout_terms","reply_failed","cancelled_order","price_reply")


def capture(agent,n,verb,diff,fee,label):
    cls=agent[0].Loom
    events=[]
    saved={}
    def watch(k):
        old=getattr(cls,k)
        saved[k]=old,k not in cls.__dict__
        def trace(ep,*args,**kw):
            out=old(ep,*args,**kw)
            data={name:getattr(ep,name,None) for name in KEYS}
            data.update(method=k,permission=bool(getattr(ep,"checkout_permission",None)))
            if k in ("act","gate","request_scope","reply_holds","quiet"):data["input"]=args[:1]
            if k=="act":data["sent"]=out is not None
            if k in ("gate","quiet") or isinstance(out,(str,int,bool)):data["result"]=out
            events.append(deepcopy(data))
            return out
        setattr(cls,k,trace)
    try:
        for k in NAMES:watch(k)
        outcome=E["play"](agent,n,verb,diff,fee,label)
    finally:
        for k,(old,inherited) in saved.items():
            if inherited:delattr(cls,k)
            else:setattr(cls,k,old)
    return dict(outcome=outcome,events=events)


def main(root,arms):
    known=json.loads((root/"outdoor.json").read_bytes())
    totals={}
    for arm in arms:
        file=root/"arms"/(arm+".py")
        assert sha256(file.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=E["F"]["load"](str(file))
        rows=known["u58"]["changes"]|known[arm]["changes"]
        result={}
        for label,verb,diff,n in (("veto","pay",0,1),("veto","check out",0,1),("approve","pay",-1,3),
                                  ("approve","pay",0,3),("waive","check out",-1,1),("ambiguous","check out",0,1),
                                  ("strict","check out",0,1),("polite","pay",0,3),("quoted","pay",0,1),("conditional","check out",-1,3)):
            rec=capture(pair,n,verb,diff,117,label)
            key=f"{label}/lines{n}/{verb}/delta{diff}/fee117"
            assert rec["outcome"]==rows[key],key
            result[key]=rec
        totals[arm]=result
    return totals


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
