"""Repeat historical controls with their original goals and inspect every changed public path."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v42-plan"
S=runpy.run_path(str(OLD/"stores-Codex.py"))
C=runpy.run_path(str(OLD/"challenge-Codex.py"))
T=runpy.run_path(str(OLD/"trace-Codex.py"))
D,stats,compare,counts=[S[i] for i in ("D","stats","compare","counts")]
read=lambda p:json.loads(p.read_bytes())
full="u42 a c w ac aw cw acw".split()
files={n:file for file,terms in dict(historic="stores public",older="adjacent pressure cross",
       owners="fresh additional",turns="entry consent followup").items() for n in terms.split()}


def setup(n):
    if n=="challenge":return C["run"]
    if n=="trace":return T["run"]
    env=S["run"].__globals__
    env["name"]=n
    if n not in ("entry","consent","followup"):env["job"]=S["S"]["study"](n)[0]
    return S["run"]


def run(path):
    report=task(path)
    if panel=="challenge":return report
    if panel=="trace":return {i:dict(errors=r["public"]["errors"],**r) for i,r in report.items()}
    return {g+"/"+i:r for g,x in report.items() for i,r in x.items()}


def check(n,base):
    if n=="trace":
        old=read(OLD/"trace-Codex.json")["arms"]
        assert {k:{x:y for x,y in v.items() if x!="errors"} for k,v in base.items()}=={**old["u41"],**old["svp"]}
    elif n!="fresh43":
        old=read(OLD/((files.get(n) or "challenge")+"-Codex.json"))
        if n!="challenge":old=old[n]
        assert stats(base)=={k:old["arms"]["svp"][k] for k in stats(base)},n


def report(rows):
    data,records,edges={},{},{}
    def ref(r):
        h=D(r)[:20]
        assert records.setdefault(h,r)==r
        return h
    base=rows["u42"]
    for k,v in rows.items():
        summary=data[k]=stats(v)
        summary["delta"]=compare(base,v)
        summary["refs"]={i:[ref(base[i]),ref(r)] for i,r in v.items() if r!=base[i]}
        summary["totals"]=[round(sum(counts(r)[j] for r in v.values()),7) for j in range(3)]
        if k!="u42":
            for x in k:
                parent=k.replace(x,"") or "u42"
                if parent in rows:edges[parent+"+"+x]=compare(rows[parent],v)
    return dict(arms=data,edges=edges,records=records)


def main(root,pins,names):
    global panel,task
    out={}
    for panel in names:
        task=setup(panel)
        keys={
            "challenge":full+["b"],"entry":full+["d","acwd","f","acwf"],
            "trace":full+["d","acwd","f","acwf"],"cross":["u42","w","acw"],
            "stores":["u42","a","c","w","acw","d","acwd","f","acwf"],
            "public":["u42","acw","d","acwd","f","acwf"],
            "pressure":["u42","acw","acwd","acwf"],
            "additional":["u42","acw","acwd"],"fresh":["u42","acw","acwd"]
        }.get(panel,["u42","acw"])
        paths=[root/(k+".py") for k in keys]
        for k,path in zip(keys,paths):assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        rows={}
        with ProcessPoolExecutor(4) as pool:
            for k,r in zip(keys,pool.map(run,paths)):
                if not rows:check(panel,r)
                rows[k]=r
                s=stats(r)
                print(panel,k,s["clean"],s["orders"],s["pay"],s["edit"],flush=True,file=sys.stderr)
        out[panel]=report(rows)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),read(Path(sys.argv[2])),sys.argv[3:]),sort_keys=True))
