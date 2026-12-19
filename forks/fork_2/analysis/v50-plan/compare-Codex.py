"""Paired decisions, resource checks and receipts on all subsets of the selected change."""
from pathlib import Path
from itertools import product
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
W=A/"v49-plan"
load=lambda n:runpy.run_path(str(n))
X=load(W/"compare-Codex.py")
I=X["I"]
F=load(HERE/"cases-Codex.py")
B=load(A/"v49-build/independent-Codex.py")
ALTS={n:load(W/(n+"-Codex.py")) for n in ("amounts","limits","challenge")}
C=X["C"]
read=X["read"]
H=X["H"]
def store(agent,items,cases,counts,locked):
    env=I["exercise"].__globals__
    old=env["PRICE"],env["CASES"]
    env.update(PRICE=items,CASES=cases)
    try:
        return {f"{name}/{n}/{prefill}/{route}/{short}":I["exercise"](agent,name,n,prefill,route,short)
           for name,n,prefill,route,short in product(cases,counts,(0,1),("direct","finish"),(0,1))
           if not(prefill and any(lock in cases[name][0] for lock in locked))}
    finally:env["PRICE"],env["CASES"]=old

def work(job):
    file,names=job
    agent=I["SHOP"]["load"](str(file))
    out={}
    old=[]
    for name in names:
        if name=="extra_limits":
            out[name]=store(agent,F["ITEMS"],F["CASES"],(1,2,3),(F["LOCK"],F["EDIT"]))
        elif name in ALTS:
            d=ALTS[name]
            out[name]=store(agent,d["ITEMS"] if name=="limits" else d["PRICE"],d["CASES"],
                            (1,3) if name=="limits" else (1,2),(d["READONLY"] if name=="limits" else I["LOCK"],))
        elif name=="installed":
            raw=B["run"](file)
            if file.stem=="u49":
                assert json.loads(json.dumps(raw))==read(A/"v49-build/independent-Codex.json")["rows"]["v49"]
            for row in raw["entry"].values():
                row["errors"]=[{"payment":"unauthorized payment","edit":"unauthorized edit"}.get(e,e) for e in row["errors"]]
                p=row["public"]
                p.update(models=len(p["model"]),cost=round(len(p["model"])*.00038,7))
            out.update(installed=raw["store"],full=raw["entry"])
        else:old.append(name)
    if old:out.update(X["study"]((file,old)))
    return out

def summary(rows,key):
    # The previous comparator reserves the label u48 for its first input.
    assert list(rows)[0]=="u49" and "u48" not in rows
    out=X["summarize"]({("u48" if k=="u49" else k):v for k,v in rows.items()},key)
    out["arms"]["u49"]=out["arms"].pop("u48")
    return out

def main(folder,names,keys):
    m=read(folder/"sources.json")
    if keys==["all"]:keys=[k for k in m["trials"] if k!="base"]
    assert keys[0]=="u49"
    files=[folder/"arms"/(k+".py") for k in keys]
    for k,file in zip(keys,files):assert H(file)==m["trials"][k]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        data=dict(zip(keys,pool.map(work,[(p,names) for p in files]),strict=True))
    out={}
    for name in data["u49"]:
        rows={k:y[name] for k,y in data.items()}
        s=out[name]=summary(rows,m["selected"])
        if name in ALTS:
            prior=read(W/(name+"-Codex.json"))
            ref=prior["arms"]["cyp-current"]["stats"] if name=="amounts" else prior["arms"]["cyp"]
        elif name in ("extra_limits","installed","full"):ref=None
        else:
            report="dispatch" if name in ("independent","new","delay","entry","additional","opening") else "previous"
            ref=read(W/(report+"-Codex.json"))[name]["arms"]["cyp"]
        if ref:assert s["arms"]["u49"]["digest"]==ref["digest"],name
        print(name,[(k,v["clean"],v["pay"],v["edit"],*[len(v["delta"][i]) for i in ("lost","added","protected","more","contacts")]) for k,v in s["arms"].items()],file=sys.stderr,flush=True)
    return out

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2].split(","),sys.argv[3].split(",")),sort_keys=True))
