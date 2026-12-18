"""Cross the proposed changes on the exact v37 store paths, retaining failed rows."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys,runpy

HERE=Path(__file__).resolve().parent
T=HERE.parent/"v37-build"
L=runpy.run_path(str(T/"stores-Codex.py"))
PIN=json.loads((T/"stores-Codex.json").read_bytes())
digest=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def prior():
    groups={}
    for g,d in PIN["arms"]["installed"]["groups"].items():
        refs={**PIN["arms"]["agent_v36"]["groups"][g]["records"],**d["records"]}
        groups[g]={k:PIN["records"][h] for k,h in refs.items()}
    return groups


def run_job(path):
    rows=json.loads(json.dumps(L["play"](path)))
    print(path.stem,[sum(not x["errors"] for x in v.values()) for v in rows.values()],file=sys.stderr)
    return path.stem,rows


def compare(first,rows):
    assert first.keys()==rows.keys()
    def cases(test):return [k for k,b in rows.items() if test(first[k],b)]
    def calls(p):return p.get("models",len(p.get("model",[])))
    return dict(cases=len(rows),clean=sum(not x["errors"] for x in rows.values()),
        orders=sum(not x["errors"] and bool(x["public"]["receipt"]) for x in rows.values()),
        gains=cases(lambda a,b:a["errors"] and not b["errors"]),
        lost=cases(lambda a,b:not a["errors"] and b["errors"]),
        added=cases(lambda a,b:set(b["errors"])-set(a["errors"])),
        protected=cases(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
        contacts=cases(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
        increased=cases(lambda a,b:len(a["public"]["calls"])<len(b["public"]["calls"]) or calls(a["public"])<calls(b["public"])),
        residual={k:r["errors"] for k,r in rows.items() if r["errors"]},
        steps=sum(len(r["public"]["calls"]) for r in rows.values()),models=sum(calls(r["public"]) for r in rows.values()),
        digest=digest(rows))


def study(paths,edges):
    baseline=prior()
    arms,records={},{}
    with ProcessPoolExecutor(3) as pool:
        data=dict(pool.map(run_job,paths))
    assert data["u37"]==baseline
    for p in paths:
        t=p.stem
        summaries={}
        for g,rows in data[t].items():
            old=baseline[g]
            summary=summaries[g]=compare(old,rows)
            summary["records"]={}
            for k,row in rows.items():
                if row==old[k]:continue
                h=digest(row)[:20]
                assert records.setdefault(h,row)==row
                summary["records"][k]=h
        arms[t]=dict(sha256=sha256(p.read_bytes()).hexdigest(),groups=summaries)
    deltas={}
    if edges:
        def parts(t):return set() if t=="u37" else set(t)
        for t,old in data.items():
            for u,new in data.items():
                if not(parts(t)<parts(u) and len(parts(u)-parts(t))==1):continue
                stats={g:compare(old[g],new[g]) for g in old}
                deltas[t+"+"+next(iter(parts(u)-parts(t)))]=dict(
                    fixed=sum(len(d["gains"]) for d in stats.values()),
                    failures={g:{k:d[k] for k in ("added","protected","lost","contacts") if d[k]} for g,d in stats.items()
                              if d["added"] or d["protected"] or d["lost"] or d["contacts"] or set(d["increased"])-set(d["gains"])})
        assert len(deltas)==32
    return dict(arms=arms,edges=deltas,records=records)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,manifest=Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())
    paths=[root/(k+".py") for k in manifest["trials"] if k!="base"]
    assert all(sha256(p.read_bytes()).hexdigest()==manifest["trials"][p.stem]["sha256"] for p in paths)
    print(json.dumps(study(paths,True),indent=1))
