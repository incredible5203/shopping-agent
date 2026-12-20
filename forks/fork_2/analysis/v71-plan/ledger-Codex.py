"""Observe permission, quote, fit and duty transitions on twelve deterministic store visits."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache,wraps
import sys,runpy,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
O=runpy.run_path("forks/fork_2/analysis/v70-build/optics-Codex.py")
METHODS="""take_note checkout_observed refresh_checkout purchase_hold purchase_duty_hold approval_hold
note_reply approval_context fit_faults pair_links assignments_fit note_cart order_holds
reply_holds total_agrees tell_total gate note_exclusions code_gate review_verdict""".split()
FIELDS="""step msg_used msg_limit checkout_permission checkout_terms mandate held_call pay_term
payment_receipt cart_at cart_seen_at pending_write checkout_pending checkout_quote_pending
checkout_stock_confirmed order_events bound""".split()
CASES="""1/sign/allow 1/sign/withdraw 1/fee/allow 1/stock/allow 4/stock/allow 4/wrong/allow
4/adapter/allow 1/first/short 4/optional/short 1/pending/allow 1/shared/allow 1/sign/next""".split()

def watch(pair):
    cls=pair[0].Loom
    events=[]
    def clean(v):
        if isinstance(v,dict):return {str(k):clean(y) for k,y in sorted(v.items(),key=lambda z:str(z[0]))}
        if isinstance(v,(list,tuple)):return [clean(y) for y in v]
        if isinstance(v,(set,frozenset)):return sorted(map(clean,v),key=str)
        if isinstance(v,(bool,float,int,str)) or v is None:return v
        return type(v).__name__
    stable=lambda v:json.dumps(clean(v),sort_keys=True)[:520]
    def wrapper(name,method):
        @wraps(method)
        def record(ep,*args,**kwargs):
            state=lambda:{k:stable(getattr(ep,k,None)) for k in FIELDS}
            entry=dict(name=name,args=stable((args,kwargs)),before=state())
            events.append(entry)
            value=method(ep,*args,**kwargs)
            entry.update(after={k:v for k,v in state().items() if v!=entry["before"][k]},output=stable(value))
            return value
        return record
    for name in METHODS:
        setattr(cls,name,wrapper(name,getattr(cls,name)))
    return events

def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=O["T"]["H"]["L"]["load"](str(path))
    events=watch(pair)
    play=[O["play"](),O["play"](True)]
    result={}
    for name in CASES:
        n,route,answer=name.split("/")
        key=(int(n),26,route,"failed-data-"+answer)
        events.clear()
        row=play[route=="shared"](pair,*key)
        assert events and any(e["name"]=="note_reply" for e in events)
        result["/".join(map(str,key))]=dict(row=row,events=events.copy())
    return result
if __name__=="__main__":
    print(json.dumps({arm:run(Path(sys.argv[1]),arm) for arm in ("u70",sys.argv[2])},sort_keys=True))
