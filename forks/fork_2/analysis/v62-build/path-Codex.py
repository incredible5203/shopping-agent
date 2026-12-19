"""Locate the first changed hardware operation. Verify traced rows against full entry point runs."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
Y=runpy.run_path(str(D/"hardware-Codex.py"))
FIELDS=("msg_used","msg_limit","notes","pending_write","cart_seen_at","cart_at","cart_lines","total_told","held_call","reply_failed","mandate","checkout_permission")
METHODS=("widen_opening","after_cart","run_calls","buy_holds","fit_hold","wider_hold","approval_hold","gate","code_gate",
         "note_reply","take_note","call_reply","purchase_hold","decline_now","tell_total","after_total","quiet","read_cart_facts","checkout_refused")


def trace(pair,key):
    cls=pair[0].Loom
    events,old=[],{}
    def wrap(name):
        fn=getattr(cls,name)
        old[name]=fn,name in vars(cls)
        def record(ep,*args,**kw):
            start=ep.step
            out=fn(ep,*args,**kw)
            d={k:getattr(ep,k,None) for k in FIELDS}
            d.update(method=name,start=start,step=ep.step,left=ep.left())
            if name=="call_reply":d["call"]=args[2]["function"]["name"]
            if name=="note_reply":d.update(question=args[-1],answer=out)
            if isinstance(out,str):d["out"]=out[:230]
            elif isinstance(out,(bool,int)) or name in ("gate","quiet"):d["out"]=out
            events.append(json.loads(json.dumps(d)))
            return out
        setattr(cls,name,record)
    try:
        for name in METHODS:
            if hasattr(cls,name):wrap(name)
        n,h,m,r=key.split("/")
        row=Y["play"](pair,int(n),int(h),m,r)
    finally:
        for name,(fn,own) in old.items():
            if own:setattr(cls,name,fn)
            else:delattr(cls,name)
    return row,events


def main(root):
    data={}
    for arm in ("u61","am"):
        p=Y["L"]["load"](str(root/"arms"/(arm+".py")))
        for study,keys in (("hardware",["1/22/price/veto","1/22/new_revision/allow","1/22/refused/allow",
                       "1/22/late/allow","1/22/unreported/allow","1/22/enum/stop",
                       "3/22/price/allow","3/22/both/stop","3/22/packs/allow","3/22/pending/allow"]),
                       ("horizons",["3/14/price/allow","3/14/both/stop","3/14/packs/allow","3/14/pending/allow",
                                 "3/14/different/stop","3/14/stock/veto","3/14/new_revision/allow"])):
            raw=json.loads((D/(study+"-Codex.json")).read_bytes())
            baseline=raw["u61"]["changes"]|raw[arm]["changes"]
            for key in keys:
                row,events=trace(p,key)
                assert row==baseline[key],(arm,key)
                data[arm+"/"+key]=events
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
