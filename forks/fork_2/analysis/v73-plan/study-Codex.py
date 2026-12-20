"""Rebase the complete store, history and approval panels onto the exact v72 outcomes."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
from hashlib import sha256
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
N=Path(__file__).parent
G=runpy.run_path(str(N/"inventory-Codex.py"))
P,V=G["P"],G["V"]
def load(d,name):return runpy.run_path(str(d/(name+"-Codex.py")))
S=load(P,"shops")
H=load(P,"histories")
D=load(V,"drafting")
A=load(V,"aquarium")
L=load(P,"labels")
O=load(P,"checkout")

def visit(job):
    root,shop,arm=job
    base=G["stores"]()[shop]
    if shop in ("aquarium","labels"):rows=(A if shop=="aquarium" else L)["run"]((root,arm,False))[1]
    else:
        delta=S["work"](job)[2]
        rows=G["G"]["stores"]()[shop]|delta["changes"]
        assert G["B"]["H"](rows)==delta["digest"]
    assert rows.keys()==base.keys()
    if arm in ("u72","layout"):assert rows==base,(arm,shop)
    return shop,arm,G["B"]["compare"](base,rows)
def mixed(root,arm,data):
    target=S["S"]["mixed"]
    before=target.__globals__["original"]
    target.__globals__["original"]=lambda shop:G["stores"]()[shop]
    try:return target(root,arm,data)
    finally:target.__globals__["original"]=before
def shops(root,scope,arms):
    allshops=G["stores"]()
    subset=allshops if scope=="all" else scope.split(",")
    jobs=[(root,s,a)for a in arms for s in subset]
    data={}
    with ProcessPoolExecutor(5) as pool:
        for s,a,r in pool.map(visit,jobs):
            data.setdefault(s,{})[a]=r
            t=r["by"]["total"]
            print(s,a,*[t.get(k,0)for k in "correct gain loss new charge extra false_reason".split()],file=sys.stderr,flush=True)
        checks=[pool.submit(mixed,root,a,data) for a in arms] if scope=="all" else []
        return dict(shops=data,alternating=dict(f.result()for f in checks))

def history(job):
    root,arm,scope=job
    out={}
    if scope=="all":out=H["all_rows"]((root,arm,scope))[1]
    if scope=="adjacent":
        out={"easel/"+k:v for k,v in H["E"]["work"]((root,arm))[1].items()}
        out["prior/permission"]=load(G["A"]/"v68-plan","permission")["run"](root,arm,"normal")
        return arm,out
    if scope=="focal":
        out={"loom/"+k:v for k,v in H["N"]["work"]((root,arm))[1].items()}
    for k,v in D["work"]((root,arm))[1].items():out["drafting/"+k]=v
    return arm,out
def histories(root,scope,arms):
    old=G["dialogs"]()
    data={}
    with ProcessPoolExecutor(4) as pool:
        for a,out in pool.map(history,[(root,a,scope)for a in arms]):
            for k,rows in out.items():
                if a in ("u72","layout"):assert rows==old[k]
                r=G["M"]["compare"](old[k],rows)
                data.setdefault(k,{})[a]=r
                print(k,a,r["correct"],len(r["gain"]),len(r["loss"]),len(r["new"]),len(r["public"]),file=sys.stderr,flush=True)
    return data

def contact(job):
    root,arm,kind=job
    _,_,trial=O["test"](job)
    prev=G["read"]("own")["u70"]["rows"] if kind=="first" else G["read"]("follow")[G["G"]["arm"]]
    rows=prev|trial["changes"]
    assert G["M"]["digest"](rows)==trial["digest"]
    return kind,arm,G["M"]["compare"](G["contacts"]()[kind],rows)
def contacts(root,scope,arms):
    data={}
    with ProcessPoolExecutor(4) as pool:
        for k,a,r in pool.map(contact,[(root,a,k)for a in arms for k in ("first","two")]):
            data.setdefault(k,{})[a]=r
            print(k,a,r["correct"],len(r["gain"]),len(r["loss"]),len(r["new"]),file=sys.stderr,flush=True)
    return data
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,mode,scope,*arms=sys.argv[1:]
    print(json.dumps(dict(shops=shops,histories=histories,contacts=contacts)[mode](Path(root),scope,arms),sort_keys=True))
