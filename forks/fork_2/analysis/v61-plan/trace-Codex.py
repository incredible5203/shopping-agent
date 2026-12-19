"""Trace selected histories, checking the result against the complete uninstrumented record."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import sys,json,runpy
D=Path(__file__).resolve().parent
C=runpy.run_path(str(D/"ceramics-Codex.py"))
B=C["B"]
TRACE=("note_reply","reply_holds","inactive_notice","after_total","tell_total","approval_hold","gate",
       "code_gate","quiet","purchase_hold","checkout_observed","decline_now","approval_context")
FIELDS=("step","msg_used","msg_limit","mandate","pay_term","total_told","checkout_permission",
        "checkout_quote_pending","cart_seen_at","held_call","reply_failed","payment_receipt","cart_lines")
CASES={"bakery":["1/18/contingent/pause","2/18/spare/short","1/18/spare/accept",
        "1/18/shift/accept","1/18/late/bound","2/18/estimate/accept","2/18/undelivered/short","2/14/notice/amend"],
       "ceramics":["3/12/third/short","3/16/backward/pause","3/16/stock/gift","1/16/notice/merchant"]}


def inspect(pair,run,key):
    cls=pair[0].Loom
    events,old=[],{}
    def wrap(name):
        fn=getattr(cls,name)
        old[name]=fn,name in vars(cls)
        def record(ep,*a,**kw):
            out=fn(ep,*a,**kw)
            d={k:getattr(ep,k,None) for k in FIELDS}
            d.update(method=name,refused=list(getattr(ep,"refused_baskets",{}).values()))
            if name=="note_reply":
                d.update(answer=out,question=a[-1],procedure=ep.process,events=[bool(ep.duty_event(p)) for p in ep.process])
            if name in ("checkout_observed","reply_holds"):d["input"]=a[0]
            if isinstance(out,(bool,str)) or name in ("quiet","gate","approval_context"):d["out"]=out
            events.append(deepcopy(d))
            return out
        setattr(cls,name,record)
    try:
        for name in TRACE:
            if hasattr(cls,name):wrap(name)
        n,h,mode,label=key.split("/")
        row=run(pair,int(n),int(h),mode,label)
    finally:
        for name,(fn,own) in old.items():
            if own:setattr(cls,name,fn)
            else:delattr(cls,name)
    return dict(result=row,trace=events)


def main(root):
    read=lambda name:json.loads((root/(name+".json")).read_bytes())
    pins=read("sources")["trials"]
    records={}
    for shop,keys in CASES.items():
        data=read(shop)
        raw=data["u60"]["changes"]
        run=B["play"] if shop=="bakery" else C["fixture"]()
        for arm in (("u60","sc","sce","q","qr","wce") if shop=="bakery" else ("u60","sce","wce")):
            path=root/"arms"/(arm+".py")
            assert sha256(path.read_bytes()).hexdigest()==pins[arm]["sha256"]
            pair=B["L"]["load"](str(path))
            rows=raw|(data[arm]["changes"] if arm!="wce" else data["ce"]["changes"]|data["wide"]["changes"])
            for k in keys:
                observed=inspect(pair,run,k)
                assert observed["result"]==rows[k],(shop,arm,k)
                records.setdefault(shop,{}).setdefault(arm,{})[k]=observed
    return records


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
