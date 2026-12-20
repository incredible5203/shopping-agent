"""Instrument the actual first checkout and fixed basket histories without replacing any decisions."""
from pathlib import Path
from functools import lru_cache,wraps
from hashlib import sha256
import sys,runpy,json
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
F=Path("forks/fork_2")
A=F/"analysis"
O=runpy.run_path(str(A/"v51-plan/answers-Codex.py"))
T=O["S"]
test=T["play"]
X=runpy.run_path(str(A/"v71-plan/trace-Codex.py"))
E=runpy.run_path(str(A/"v71-build/orders-Codex.py"))
def probe(root,arm):
    path=root/"arms"/(arm+".py")
    digest=sha256(path.read_bytes()).hexdigest()
    assert digest==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    site=T["S"]["F"]["load"](str(path))
    cls=site[0].Loom
    state="msg_used msg_limit mandate held_call checkout_blocked pay_term pending_write checkout_quote_pending checkout_pending shopper_words order_events process personal_stop".split()
    out=[]
    def wrapper(name,method):
        @wraps(method)
        def watch(ep,*a,**kw):
            def fields():return {k:str(getattr(ep,k,None))[:110] for k in state}
            before=fields()
            row=dict(name=name,args=str(a)[:125],before=before)
            out.append(row)
            result=method(ep,*a,**kw)
            row.update(output=str(result)[:140],delta={k:v for k,v in fields().items() if before[k]!=v})
            return result
        return watch
    for name in "note_reply purchase_hold purchase_duty_hold act run_calls carry_out decline_now answer_turn gate refusal_stands".split():
        setattr(cls,name,wrapper(name,getattr(cls,name)))
    test.__globals__.update(CODE="p-57ad31",COST=1379,FEE=108,ASK="May I check out?",CAP=T["CAP"].format(1487),APPROVAL=T["APPROVAL"])
    args=sys.argv[:]
    sys.argv.append("--duty")
    try:row=test(site,12,O["OPEN"][0],1487,"I will pay myself.",False)
    finally:sys.argv[:]=args
    return dict(sha256=digest,row=row,events=out)
def orders(root,arm):
    path=root/"arms"/(arm+".py")
    pair=X["L"](str(path))
    events,old=X["instrument"](pair)
    cls=pair[0].Loom
    capture=cls.note_reply
    exe=X["F"]["I"]["exercise"]
    exe.__globals__.update(CASES=E["TERMS"],PRICE=E["ITEMS"])
    out={}
    for mode in ("normal","early"):
        for name in "again strict replace first self quoted print prep restart over signal equal afterprint".split():
            if name not in E["TERMS"]:continue
            def trigger(ep,*args,**kw):
                if mode=="early" and not ep.msg_used:ep.order_events["price",1]=ep.step
                return capture(ep,*args,**kw)
            events.clear()
            cls.note_reply=trigger
            row=exe(pair,name,1,0,"direct",0)
            out["easel/"+mode+"/"+name+"/1/0/direct"]=dict(contacts=events.copy(),row=row)
    cls.note_reply=old
    return out
if __name__=="__main__":
    root=Path(sys.argv[1])
    print(json.dumps({arm:dict(first=probe(root,arm),orders=orders(root,arm)) for arm in sys.argv[2:]},sort_keys=True))
