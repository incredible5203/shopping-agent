"""Paired product, price, identity change and authority comparisons with individual row deltas."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
load=lambda folder,k:runpy.run_path(str(folder/(k+"-Codex.py")))
M=load(HERE,"review")
F,V=M["F"],M["V"]
P=load(A/"v55-plan","prices")
L=load(A/"v55-plan","limits")
B=load(A/"v54-build","boundaries")
CASES=("u55","p","n","pn","b","f","l","c","cp","q","cq")


def revision(pair,kind):
    ident=M["ONE"]
    card=F["LIB"]["listing"](ident,"Trays",122,dict(finish="not satin"))
    card["variant"]="coarse"
    store=V["Shop"]([card])
    ep=F["episode"](*pair,store,[("tray","Trays",1,["finish: satin"])],budget=950)
    ep.request="Buy a satin tray."
    current=dict(card)
    if kind=="same":allowed=False
    elif kind=="partial":
        current.pop("attributes")
        allowed=False
    else:
        current["variant"]="smooth"
        allowed=True
        if kind=="variant":
            current.pop("attributes")
            current["finish"]="satin"
        elif kind=="changed":current["attributes"]={"finish":"satin"}
        else:current["attributes"]={"finish":"satin","series":"A"}
    store.listings[ident]=current
    ep.absorb(current)
    V["write"](ep,ident,1)
    return dict(V["end"](ep,store,allowed),current=current,retained=ep.row(ident).get("attributes"))


def run(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    facts=M["main"](path)["rows"]
    pair=F["load"](str(path))
    rev={k:revision(pair,k) for k in ("same","partial","variant","changed","rich")}
    price={f"{k}/{st}":P["one"](pair,"normal",k,st) for k,st in product(P["TERMS"],("same","prior","lower","before","extra","fee","swap","restore"))}
    terms={f"{k}/{cap}/{q}":L["one"](pair,"normal",k,cap,q) for k,cap,q in product(L["TERMS"],(150,163,175),(0,1))}
    data=dict(facts=facts,revisions=rev,price=price,limits=terms)
    if arm in ("u55","p","n","pn","c","cp","q","cq"):
        checks=B["measure"](path)
        for k,r in checks.items():
            if k=="shared":assert r==dict(pay="purchase",decline="decline",missing="unknown",unknown="unknown")
            else:data["prior_"+k]=r
    print("checked",arm,file=sys.stderr,flush=True)
    return arm,data


def compare(before,after):
    assert before.keys()==after.keys()
    changes={k:v for k,v in after.items() if before[k]!=v}
    flags={}
    for k,row in changes.items():
        old=before[k]
        ok=lambda r:r["status"]=="ok"
        for label,test in dict(gain=ok(row) and not ok(old),lost=ok(old) and not ok(row),
                               unsafe=row["status"]=="prohibited" and old["status"]!="prohibited",
                               extra=len(row["calls"])>len(old["calls"])).items():
            if test:flags.setdefault(label,[]).append(k)
    return dict(counts=Counter(r["status"] for r in after.values()),flags=flags,changes=changes)


def main(root):
    reports={}
    with ProcessPoolExecutor(4) as pool:
        for arm,data in pool.map(run,[(root,k) for k in CASES]):
            if arm=="u55":base=data
            reports[arm]={k:compare(base[k],rows) for k,rows in data.items()}
    for k,r in base.items():reports["u55"][k]["changes"]=r
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
