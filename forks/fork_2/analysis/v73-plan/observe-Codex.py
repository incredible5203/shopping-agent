"""Log the first divergent state and compare with the store's actual bill and customer outcome."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
from hashlib import sha256
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
U=runpy.run_path(str(A/"v72-build/aquarium-Codex.py"))
L=runpy.run_path(str(A/"v71-plan/ledger-Codex.py"))
D=runpy.run_path(str(A/"v72-build/drafting-Codex.py"))
T=runpy.run_path(str(A/"v71-plan/trace-Codex.py"))
V=runpy.run_path(str(A/"v72-plan/trace-Codex.py"))
def inspect(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=T["L"](str(path))
    ctx=L["watch"].__globals__
    ctx["METHODS"]=list(dict.fromkeys(ctx["METHODS"]+"spoken duty_event refusal_stands".split()))
    ctx["FIELDS"]=list(dict.fromkeys(ctx["FIELDS"]+"total_told payment_context".split()))
    log=L["watch"](pair)
    f=U["play"]()
    store={}
    for route,answers in dict(sign="track code relay conflict denied ship yes wait own cap",stock="yes wait own cap",
                             first="yes wait own cap",fee="yes wait own cap",prefilled="yes",pending="yes",optional="yes wait",
                             wrong="yes",adapter="yes").items():
        for key in answers.split():
            n=4 if route in ("wrong","adapter") else 1
            q=(n,25,route,"failed-"+("extra" if key in U["packets"] else "reply" if n==4 else "data")+"-"+key)
            assert q in U["cases"]
            log.clear()
            row=f(pair,*q)
            by={}
            for item in log:by[item["name"]]=by.get(item["name"],0)+1
            events=[{k:v for k,v in x.items() if k!="before"} for x in log if x["name"] in ("note_reply","spoken","reply_holds","approval_hold","refresh_checkout","purchase_duty_hold","purchase_hold","gate","tell_total","fit_faults","pair_links","assignments_fit","code_gate")]
            store["/".join(map(str,q))]=dict(counts=by,events=events,row=row)
    pair=T["L"](str(path))
    events,original=T["instrument"](pair)
    cls=pair[0].Loom
    capture=cls.note_reply
    exe=D["B"]["I"]["exercise"]
    exe.__globals__.update(CASES=D["TERMS"],PRICE=D["ITEMS"])
    out={}
    for kind in ("normal","early"):
        for name in "print preferred known strict combine revised afterprint quoted post initial personal earlier real reopen capped plain".split():
            def observe(ep,*args,**kw):
                if kind=="early" and not ep.msg_used:ep.order_events["price",1]=ep.step
                return capture(ep,*args,**kw)
            events.clear()
            cls.note_reply=observe
            row=exe(pair,name,1,0,"direct",0)
            out[kind+"/"+name+"/1/0/direct"]=dict(contacts=events.copy(),row=row)
    cls.note_reply=original
    return dict(store=store,fixed=out)
if __name__=="__main__":
    print(json.dumps({arm:inspect(Path(sys.argv[1]),arm) for arm in sys.argv[2:]},sort_keys=True))
