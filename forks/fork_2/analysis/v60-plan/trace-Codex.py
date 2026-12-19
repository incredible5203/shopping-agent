"""Log the first divergent decision, then verify the uninstrumented actions and receipt."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import json,sys,runpy
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v59-build/independent-Codex.py"))
CASES=[(1,13,"duty",label,0) for label in ("veto","now","never","allow","correct","vendor","failed")]+[
       (3,24,"ordinary","allow",1),(1,13,"ordinary","allow",0),(1,13,"ordinary","conditional",1),
       (3,13,"prefilled","veto",0),(3,24,"fallback","veto",0)]
OBSERVE=("note_reply","tell_total","approval_context","reply_holds","approval_hold","gate","code_gate",
         "after_total","refusal_stands","checkout_observed","check_payment_scope","purchase_hold","decline_now","quiet")
FIELDS=("step","msg_used","msg_limit","pay_term","mandate","reply_failed","total_told","held_call","cart_seen_at",
        "checkout_permission","checkout_terms","checkout_quote_pending","payment_receipt","cancelled_order")


def capture(pair,case):
    cls=pair[0].Loom
    events,old=[],{}
    def wrap(name):
        base=getattr(cls,name)
        old[name]=base,name in vars(cls)
        def record(ep,*args,**kw):
            result=base(ep,*args,**kw)
            d={key:getattr(ep,key,None) for key in FIELDS}
            d["refused"]=list(getattr(ep,"refused_baskets",{}).values())
            if name in ("checkout_observed","reply_holds","gate","approval_hold","quiet"):d["input"]=args[:1]
            if name=="note_reply":
                d["answer"]=result
                d["question"]=args[-1]
            if name in ("approval_context","gate","code_gate","quiet") or isinstance(result,(str,bool)):d["result"]=result
            d["method"]=name
            events.append(deepcopy(d))
            return result
        setattr(cls,name,record)
    try:
        for name in OBSERVE:
            if hasattr(cls,name):wrap(name)
        row=I["play"](pair,*case)
    finally:
        for name,(fn,own) in old.items():
            if own:setattr(cls,name,fn)
            else:delattr(cls,name)
    return dict(result=row,trace=events)


def main(root):
    data=json.loads((root/"art.json").read_bytes())
    original=json.loads((A/"v59-build/independent-Codex.json").read_bytes())
    base=original["u58"]["changes"]|original["gfmj"]["changes"]
    results={}
    for arm in ("u59","n","ne","pr","nepr"):
        file=root/"arms"/(arm+".py")
        assert sha256(file.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=I["F"]["load"](str(file))
        ref=base|data[arm]["changes"]
        for case in CASES:
            k="/".join(map(str,case))
            entry=capture(pair,case)
            assert entry["result"]==ref[k]
            results.setdefault(arm,{})[k]=entry
    return results


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
