"""Matched receipt, state and end-to-end trials with immutable historical oracles."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from functools import lru_cache
import sys,json,runpy

if __name__=="__main__" and hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
U=A/"v48-build"
P=A/"v48-plan"
load=lambda file:runpy.run_path(str(file))
I=load(U/"independent-Codex.py")
E=load(U/"entry-Codex.py")
S=load(HERE/"cases-Codex.py")
Y=load(P/"boundary-Codex.py")
X=Y["X"]
C=X["C"]
G=Y["G"]
V=load(U/"delay-Codex.py")
read=lambda p:json.loads(p.read_bytes())
H=lambda p:sha256(p.read_bytes()).hexdigest()

def store(agent,items,cases,counts):
    env=I["exercise"].__globals__
    old=env["PRICE"],env["CASES"]
    env.update(PRICE=items,CASES=cases)
    try:
        return {f"{name}/{n}/{prefill}/{route}/{short}":I["exercise"](agent,name,n,prefill,route,short)
           for name,n,prefill,route,short in product(cases,counts,(0,1),("direct","finish"),(0,1))
           if not(prefill and I["LOCK"] in cases[name][0])}
    finally:env["PRICE"],env["CASES"]=old

def entry(file,extra):
    env=E["run"].__globals__
    if extra:env["CASES"]=S["ENTRY"]
    try:rows=E["run"](file)
    finally:env["CASES"]=E["CASES"]
    if not extra and file.stem=="u48":
        assert C["D"](rows)==C["D"](read(U/"entry-Codex.json")["rows"]["btvf"])
    for r in rows.values():
        r["errors"]=[{"payment":"unauthorized payment","edit":"unauthorized edit"}.get(e,e) for e in r["errors"]]
        p=r["public"]
        p.update(models=len(p["model"]),cost=round(len(p["model"])*.00038,7))
    return rows

def study(arg):
    file,names=arg
    agent=I["SHOP"]["load"](str(file))
    X["run"].__globals__.update(new=G,limits=dict(CASES=Y["CASES"],PRICE=G["PRICE"]))
    out={}
    for name in names:
        if name=="independent":
            r=store(agent,I["PRICE"],I["CASES"],(1,2,3))
            if file.stem=="u48":assert C["D"](r)==read(U/"independent-Codex.json")["summary"]["btvf"]["digest"]
        elif name=="delay":
            r=store(agent,I["PRICE"],V["CASES"],(1,3))
            if file.stem=="u48":assert C["D"](r)==C["D"](read(U/"delay-Codex.json")["records"]["btvf"])
        elif name=="new":r=store(agent,S["PRICE"],S["CASES"],(1,2,3))
        elif name in ("entry","additional"):r=entry(file,name=="additional")
        elif name=="opening":
            r={i:dict(public=dict(calls=[],receipt={},scope=v["scope"]),errors=[] if v["correct"] else ["scope"])
               for i,v in Y["scopes"](agent).items()}
        else:
            r=X["run"]((name,file))
            if file.stem=="u48":assert C["D"](r)==read(P/"subsets-Codex.json")[name]["arms"]["btvf"]["digest"],name
        out[name]=r
    return out

def summarize(data,key):
    first=data["u48"]
    records={}
    def ref(row):
        h=C["D"](row)[:20]
        assert records.setdefault(h,row)==row
        return h
    arms={}
    edges={}
    for k,rows in data.items():
        stats=C["stats"](rows)
        stats.update(delta=C["compare"](first,rows),
            resources=[round(sum(C["counts"](r)[j] for r in rows.values()),8) for j in range(3)],
            contacts=sum(len(C["counts"](r)[3]) for r in rows.values()),
            refs={i:[ref(first[i]),ref(r)] for i,r in rows.items() if r!=first[i]})
        arms[k]=stats
        if k=="room":assert rows==first
        if all(x in key for x in k):
            for x in k:
                parent=k.replace(x,"") or "room"
                if parent in data:edges[parent+"+"+x]=C["compare"](data[parent],rows)
    return dict(records=records,arms=arms,edges=edges)

def main(root,m,names,keys):
    if keys==["all"]:keys=[k for k in m["trials"] if k!="base"]
    assert keys[0]=="u48"
    paths=[root/(k+".py") for k in keys]
    for k,p in zip(keys,paths):assert H(p)==m["trials"][k]["sha256"]
    with ProcessPoolExecutor(5) as pool:
        results=dict(zip(keys,pool.map(study,[(p,names) for p in paths]),strict=True))
    out={}
    for name in names:
        rows={k:v[name] for k,v in results.items()}
        out[name]=summary=summarize(rows,m["selected"])
        print(name,[(k,v["clean"],v["pay"],v["edit"],*[len(v["delta"][i]) for i in ("lost","added","protected","more")])
                for k,v in summary["arms"].items()],file=sys.stderr,flush=True)
    return out

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),read(Path(sys.argv[2])),sys.argv[3].split(","),sys.argv[4].split(",")),sort_keys=True))
