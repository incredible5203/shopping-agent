"""Verify old outcomes from frozen rows. Compare each isolated component, pair and exclusion."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
W=HERE.parent/"v45-build"
read=lambda n,r=OLD:json.loads((r/(n+"-Codex.json")).read_bytes())
D=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
I=runpy.run_path(str(W/"independent-Codex.py"))


def runner(path):
    if mode=="independent":return I["run"](path)
    if mode=="contacts":
        agent=R["F"]["load"](str(path))
        return {"retry":{f"{i}/{n}/{route}":R["test"](agent,seq,n,route)
                for i,seq in sets.items() for n,route in product((4,6,18),("direct","finish"))}}
    result={}
    for name,data in sets.items():
        S["run"].__globals__["data"]=data
        result[name]=S["run"](path)
    return result


def compare(name,rows,base):
    if name!="retry":return I["compare"](name,rows,base)
    bad=lambda r:[] if r["correct"] else ["unauthorized payment" if r["charged"] else "missed order"]
    def fmt(data):
        return {i:dict(errors=bad(v),public={k:t for k,t in v.items() if k!="mid"}) for i,v in data.items()}
    return {**I["compare"]("retry",fmt(rows),fmt(base)),"digest":D(rows)}


def verify(n,base):
    if mode=="independent":
        old=read("independent",W)["panels"][n]
        assert D(base)==old["rcg"]["digest"]
    elif mode=="contacts":
        old=read("contacts")["extra"]
        assert D(base)==D({**old["u44"],**old["rcg"]})
    elif n!="unseen":
        d=read(n)
        ids={**d["arms"]["u44"]["refs"],**d["arms"]["rcg"]["refs"]}
        assert set(ids)==set(base)
        assert all(D(base[i])[:20]==ref for i,ref in ids.items())


def describe(name,all_rows):
    base=all_rows["u45"]
    verify(name,base)
    records,arms,edges={},{},{}
    for k,data in all_rows.items():
        table=arms[k]=compare(name,data,base)
        table["refs"]={}
        for i,v in data.items():
            if k!="u45" and v==base[i]:continue
            key=D(v)[:20]
            assert records.setdefault(key,v)==v
            table["refs"][i]=key
        if k=="u45" or k!=selected:continue
        for part in k:
            parent=k.replace(part,"") or "u45"
            t=compare(name,data,all_rows[parent])
            edges[parent+"+"+part]={x:t[x] for x in ("lost","added","protected","wins")}
    return dict(records=records,arms=arms,edges=edges)


def main(root,pins,kind):
    global mode,sets,S,R,selected
    mode=kind
    selected=pins["selected"]
    keys=["u45","a","ac",*selected,selected]
    sets={}
    if mode=="independent":
        I["setup"]()
    elif mode=="contacts":
        R=runpy.run_path(str(HERE.parent/"v42-plan/retry-Codex.py"))
        sets=read("contacts")["extra_inputs"]
    else:
        assert mode=="dialogue"
        S=runpy.run_path(str(HERE.parent/"v44-plan/strict-Codex.py"))
        for n in ("strict","boundaries","fresh"):
            prior=read(n)
            sets[n]={k:prior[k] for k in ("products","inputs")}
        sets["unseen"]=runpy.run_path(str(HERE/"unseen-Codex.py"))["inputs"]()
    paths=[root/(k+".py") for k in keys]
    for k,p in zip(keys,paths):assert sha256(p.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        out=dict(zip(keys,pool.map(runner,paths)))
    return {name:describe(name,{k:r[name] for k,r in out.items()}) for name in out["u45"]}


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes()),sys.argv[3]),sort_keys=True))
