"""Paired opening decisions and normalized approval duties, including nonqualifying processes."""
from pathlib import Path
from itertools import product
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
W=HERE.parent/"v50-plan"
P=runpy.run_path(str(W/"clauses-Codex.py"))
H=lambda f:sha256(f.read_bytes()).hexdigest()
duty=dict(when="order",step="Ask me for approval before ordering.",messages=1)
plans=[(1,[duty]),(2,[duty]),(1,[dict(duty,when="choose")]),(1,[dict(duty,when="end")]),
       (1,[dict(duty,step="If the price changes, ask me for approval.")]),
       (1,[dict(duty,step="Tell me the total.")]),(1,[dict(duty,messages=2)]),
       (1,[duty,dict(duty,when="end")]),(1,[]),(0,[duty]),(1,[dict(duty,step="Ask for my confirmation.")])]
def work(path):
    orig=P["work"](path)
    ag=P["S"]["F"]["load"](str(path))
    out={}
    for n,h,c,a,rev,proc in product((1,2),range(3),range(6),range(4),(0,1),range(len(plans))):
        goods=P["GOODS"][:n]
        seq=[P["HOLDS"][h],P["LIMITS"][c],P["NEUTRAL"][a]]
        q="Order "+" and ".join("one "+g[0] for g in goods)+". "+" ".join(s for s in (seq[::-1] if rev else seq) if s)
        messages,process=plans[proc]
        ep,store=P["S"]["start"](ag,goods,[],q,["Waiting."]*messages,budget=2370,process=process)
        assert not store.calls and not store.messages and not ep.msg_used and not ep.model_rows
        assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
        out[(n,h,c,a,rev,proc)]=dict(scope=ep.mandate,price=ep.pay_term,hold=bool(getattr(ep,"price_hold",False)),
             marker=getattr(ep,"scheduled_cap",None),cart=bool(getattr(ep,"basket_clause",False)),
             budget=ep.budget,limits=repr(ep.spending_limits),messages=ep.msg_limit,
             process=ep.process,goods=[(i.name,i.qty,i.musts) for i in ep.items])
    return P["digest"](list(orig.values())),out

def main(folder):
    pins=json.loads((folder/"sources.json").read_bytes())
    files={k:folder/"arms"/(k+".py") for k in pins["trials"] if k!="base"}
    for k,path in files.items():assert H(path)==pins["trials"][k]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        data=dict(zip(files,pool.map(work,files.values()),strict=True))
    old=json.loads((W/"clauses-Codex.json").read_bytes())["arms"]["gp"]
    result={}
    first=data["u50"][1]
    for k,(digest,rows) in data.items():
        assert digest==old["digest"] and old["cases"]==864
        assert rows.keys()==first.keys()
        changed={}
        for i,v in rows.items():
            n,h,c,a,rev,proc=i
            f=first[i]
            if f==v:continue
            assert k in ("a","ab") and proc in (0,10) and f["scope"]=="hold" and h and c<=1,(i,k,f,v)
            goal=(1309 if c==0 else 0,False)
            assert f["price"] in (None,goal) and dict(f,price=goal,marker=goal,hold=True)==v
            changed["/".join(map(str,i))]=[f["price"],v["price"]]
        result[k]=dict(digest=P["digest"](list(rows.values())),original=digest,cases=len(rows),
             changed=changed,recovered=sum(old is None for old,new in changed.values()))
    assert result["a"]==result["ab"] and result["u50"]==result["room"]==result["b"]
    return dict(order="items, approval, limit, other clause, reverse, process",plans=plans,approval=P["HOLDS"],
        limits=P["LIMITS"],extra=P["NEUTRAL"],goods=P["GOODS"],arms=result)
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
