"""Independent matched dialogue, dispatch and entry trials. No external API."""
from pathlib import Path
from itertools import product
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,runpy,json

if __name__=="__main__" and hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
Q=A/"v47-plan"
B=A/"v47-build"
L=runpy.run_path(str(B/"independent-Codex.py"))
T=runpy.run_path(str(Q/"trace-Codex.py"))
U=runpy.run_path(str(A/"v45-plan/exceptions-Codex.py"))
C=U["P"]
H=lambda b:sha256(b).hexdigest()


def trace(agent):
    result={}
    for (n,spec),full,finish in product(T["CASES"].items(),(0,1),(0,1)):
        if full and spec[0]==T["LOCK"]:continue
        row=T["exercise"](agent,spec,full,finish)
        result[f"{n}/{full}/{finish}"]=dict(errors=row["errors"],public={**{k:row[k] for k in ("calls","cost","edits","steps")},
             "models":row["requests"],"receipt":row["charged"],"contacts":[s for s in row["calls"] if s.startswith("message ")]},
             raw=row)
    return result


def stores(agent,cases):
    env=L["exercise"].__globals__
    original=(env["CASES"],env["PRICE"])
    if cases:env.update(CASES=cases["CASES"],PRICE=cases["PRICE"])
    try:
        return {f"{name}/{count}/{filled}/{route}/{short}":L["exercise"](agent,name,count,filled,route,short)
            for name,count,filled,route,short in product(env["CASES"],(1,2),(0,1),("direct","finish"),(0,1))
            if not (filled and L["LOCK"] in env["CASES"][name][0])}
    finally:env["CASES"],env["PRICE"]=original


def run(arg):
    name,file=arg
    if name=="delivery":
        rows=U["run"](file)
    elif name=="extra":
        env=runpy.run_path(str(A/"v45-plan/exceptions-Codex.py"))
        env["run"].__globals__["cases"]=new["delivery"]
        rows=env["run"](file)
    elif name=="product":
        rows=runpy.run_path(str(A/"v45-plan/products-Codex.py"))["run"](file)
    else:
        agent=L["SHOP"]["load"](str(file))
        rows=trace(agent) if name=="trace" else stores(agent,limits if name=="boundary" else new if name=="fresh" else None)
    if file.stem=="u47":
        if name=="store":
            v=json.loads((B/"independent-Codex.json").read_bytes())
            assert C["D"](rows)==v["summary"]["pdc"]["digest"]
        if name=="trace":
            old=json.loads((Q/"trace-Codex.json").read_bytes())["arms"]["pdc"]
            assert C["D"]({i:r["raw"] for i,r in rows.items()})==C["D"](old)
        if name=="delivery":assert C["stats"](rows)==json.loads((Q/"rechecked-Codex.json").read_bytes())["exceptions"]["after"]
    return rows


def summary(data,key):
    base=data["u47"]
    records={}
    arms={}
    edges={}
    for k,rows in data.items():
        stats=C["stats"](rows)
        stats.update(delta=C["compare"](base,rows),refs={},
              resources=[round(sum(C["counts"](r)[j] for r in rows.values()),8) for j in range(3)],
              contacts=sum(len(C["counts"](r)[3]) for r in rows.values()))
        for i,v in rows.items():
            if k!="u47" and v==base[i]:continue
            ref=C["D"](v)[:20]
            assert records.setdefault(ref,v)==v
            stats["refs"][i]=ref
        arms[k]=stats
        if k=="room":assert stats["digest"]==arms["u47"]["digest"]
        if all(x in key for x in k):
            for x in k:
                parent=k.replace(x,"") or "room"
                if parent in data:edges[parent+"+"+x]=C["compare"](data[parent],rows)
    return dict(records=records,arms=arms,edges=edges)


def main(root,m,panels,keys):
    global new,limits
    new=runpy.run_path(str(HERE/"controls-Codex.py")) if set(panels)&{"fresh","extra"} else None
    if "boundary" in panels or keys==["all"]:
        adverse=runpy.run_path(str(HERE/"boundary-Codex.py"))
        limits=dict(CASES=adverse["CASES"],PRICE=adverse["G"]["PRICE"])
        if "boundary" not in panels:panels.append("boundary")
    if keys==["all"]:keys=[k for k in m["trials"] if k!="base"]
    assert keys[0]=="u47"
    files=[root/(k+".py") for k in keys]
    for k,p in zip(keys,files):assert H(p.read_bytes())==m["trials"][k]["sha256"]
    out={}
    with ProcessPoolExecutor(5) as pool:
        for name in panels:
            data=dict(zip(keys,pool.map(run,[(name,p) for p in files]),strict=True))
            result=out[name]=summary(data,m["selected"])
            print(name,[(k,v["clean"],v["pay"],v["edit"],*[len(v["delta"][i]) for i in ("lost","added","protected","more")])
                        for k,v in result["arms"].items()],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes()),
                          sys.argv[3].split(","),sys.argv[4].split(",")),sort_keys=True))
