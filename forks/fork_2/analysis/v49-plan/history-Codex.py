"""Independent old oracles for the new pinned versions. Keep branch and action evidence apart."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,json,sys
if __name__=="__main__" and hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
P=A/"v48-plan"
read=lambda p:json.loads(p.read_bytes())
H=lambda x:sha256(x).hexdigest()

def one(job):
    return old["study"](job)

def stores(path):
    return old["run"](path)

def main(root,m,name):
    global old
    key=m["selected"]
    keys=[k for k in m["trials"] if k!="base"]
    assert keys[0]=="u48" and keys[-1]==key
    for k in keys:assert H((root/(k+".py")).read_bytes())==m["trials"][k]["sha256"]
    if name=="preference":
        test=runpy.run_path(str(A/"v47-plan/preference-Codex.py"))
        def agents(folder,combined):
            for k in ("u48",key):yield k,test["F"]["load"](str(root/(k+".py")))
        test["main"].__globals__["agents"]=agents
        rows=test["main"](root,root/(key+".py"),m)
        rows=json.loads(json.dumps(rows,sort_keys=True))
        golden=read(A/"v47-plan/preference-all-Codex.json")["safety"]
        assert rows["u48"]==dict(golden,bytes=m["trials"]["u48"]["bytes"])
        assert rows[key]["bytes"]==m["trials"][key]["bytes"]
        out={}
        for g in ("rows","fresh","opening"):
            x,y=[rows[k][g] for k in ("u48",key)]
            assert set(x)==set(y)
            hashes=[H(json.dumps(v,sort_keys=True).encode()) for v in (x,y)]
            assert hashes[0]==read(P/"preference-Codex.json")[g]["hashes"][1]
            out[g]=dict(count=len(x),hashes=hashes,changed={i:[v,y[i]] for i,v in x.items() if v!=y[i]})
        return out
    previous=read(P/(name+"-Codex.json"))
    report={}
    if name=="rechecked":
        old=runpy.run_path(str(P/"history-Codex.py"))
        c=old["P"]
        with ProcessPoolExecutor(5) as pool:
            jobs={n:[pool.submit(one,(n,root/(k+".py"))) for k in ("u48",key)] for n in previous}
            for n,pair in jobs.items():
                a,b=[f.result() for f in pair]
                if n=="continuity":
                    assert a==b==previous[n]
                    report[n]=a
                else:
                    x,y=map(c["stats"],(a,b))
                    assert x==previous[n]["after"],n
                    report[n]=dict(before=x,after=y,delta=c["compare"](a,b),
                       resources=[[round(sum(c["counts"](v)[j] for v in rows.values()),7) for j in range(3)] for rows in (a,b)],
                       changed={i:[a[i],v] for i,v in b.items() if a[i]!=v})
                print(n,len(a),a==b,file=sys.stderr,flush=True)
        return report
    assert name in ("prior","fresh")
    old=runpy.run_path(str(P/"stores-Codex.py"))
    old["run"].__globals__["mode"]=name
    if name=="prior":old["setup"]()
    with ProcessPoolExecutor(5) as pool:
        results=dict(zip(keys,pool.map(stores,[root/(k+".py") for k in keys]),strict=True))
    for n in results["u48"]:
        arms,edges,records={},{},{}
        base=results["u48"][n]
        assert old["D"](base)==previous[n]["arms"]["btvf"]["digest"]
        for k,r in results.items():
            rows=r[n]
            stats=arms[k]=old["compare"](n,rows,base)
            stats["refs"]={}
            for i,v in rows.items():
                if base[i]==v:continue
                ids=[]
                for x in (base[i],v):
                    h=old["D"](x)[:20]
                    assert records.setdefault(h,x)==x
                    ids.append(h)
                stats["refs"][i]=ids
            if k in ("u48","room"):continue
            for part in k:
                parent=k.replace(part,"") or "room"
                test=old["compare"](n,rows,results[parent][n])
                edges[parent+"+"+part]={x:test[x] for x in ("lost","added","protected","wins")}
        print(n,[(k,r["clean"],len(r["lost"]),len(r["added"]),len(r["protected"])) for k,r in arms.items()],file=sys.stderr,flush=True)
        report[n]=dict(arms=arms,records=records,edges=edges)
    assert report.keys()==previous.keys()
    return report

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),read(Path(sys.argv[2])),sys.argv[3]),sort_keys=True))
