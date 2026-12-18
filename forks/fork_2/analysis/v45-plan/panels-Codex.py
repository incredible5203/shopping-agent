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
full="u44 room r c g rc rg cg rcg".split()
files={n:file for file,terms in dict(history="stores public",limits="adjacent pressure cross",
       owners="fresh additional",dialogue="challenge trace entry consent followup").items() for n in terms.split()}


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
    old=read(HERE.parent/"v44-plan"/(files[n]+"-Codex.json"))[n]["arms"]["ncq"]
    assert stats(base)=={k:old[k] for k in stats(base)},n


def report(rows):
    data,records,edges={},{},{}
    def ref(r):
        h=D(r)[:20]
        assert records.setdefault(h,r)==r
        return h
    base=rows["u44"]
    for k,v in rows.items():
        summary=data[k]=stats(v)
        summary["delta"]=compare(base,v)
        summary["refs"]={i:[ref(base[i]),ref(r)] for i,r in v.items() if r!=base[i]}
        summary["totals"]=[round(sum(counts(r)[j] for r in v.values()),7) for j in range(3)]
        if k not in ("u44","room"):
            for x in k:
                parent=k.replace(x,"") or "u44"
                if parent in rows:edges[parent+"+"+x]=compare(rows[parent],v)
    return dict(arms=data,edges=edges,records=records)


def main(root,pins,names):
    global panel,task
    out={}
    for panel in names:
        task=setup(panel)
        keys={
            "challenge":full+["b"],"entry":full+["p","rcgp"],
            "trace":full+["p","rcgp"],"cross":["u44","r","c","g","rcg"],
            "stores":["u44","r","c","g","rcg","p","rcgp"],
            "public":["u44","rcg","p","rcgp"],
            "pressure":["u44","rcg","rcgp"],
            "additional":["u44","rcg","rcgp"],"fresh":["u44","rcg","rcgp"]
        }.get(panel,["u44","rcg"])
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
