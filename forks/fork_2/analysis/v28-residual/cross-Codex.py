"""Evaluate all subsets on common old fixtures, independent new probes, and scripted model loops."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
IN=HERE.parent/"v28-integration"
module=lambda d,k:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda d,k:json.loads((d/(k+"-Codex.json")).read_bytes())
pins=read(HERE,"approval")["trials"]
U=module(IN,"interactions")
X=module(IN,"compact-authority-check")
S,P,R=[module(HERE,k) for k in ("scope-study","price-check","reply-check")]
J,digest=U["J"],U["digest"]


def project(row):
    if isinstance(row,tuple): row=row[0]
    good=next((row[k] for k in ("ok","correct","passed") if k in row),not row.get("errors",[]))
    data={k:v for k,v in row.items() if k not in ("detail","scope","local_limit","initial_scope")}
    return dict(data,success=bool(good))


def evaluate(job):
    path,paid=job
    name=path.stem
    pin={k:v for k,v in pins[name].items() if k!="methods"}
    _,result=U["check"]((path,paid,pin))
    previous=read(IN,"interactions")
    if name=="base":
        assert digest(result)==previous["full_digests"]["combined"]
    agent=J["F"]["load"](str(path))
    original=result["groups"]
    out=dict(original)
    out.update(full_loop=result["full_loop"],live=result["live"])
    extra=X["endpoints"](agent)
    if name=="base":
        assert all(X["digest"](v)==read(IN,"compact-authority-check")["comparisons"][k]["sha256"]
                   for k,v in extra.items())
    out.update({"extended."+k:v for k,v in extra.items()})
    out["scope.fresh"]=S["E"]["exercise"](agent,S["fresh"]())
    out["scope.loop"]=S["loops"](agent)
    out["price.fresh"]=P["evaluate"]((name,path))[1]["fresh"]
    for k,data in R["evaluate"](path,False).items():
        out["reply."+k]={key:value[0] for key,value in data.items()}
    for k,rows in result["prior"].items():
        out["prior."+k]={i:r for i,r in enumerate(rows)}
    out["dispatch"]={k:dict(ok=True,value=digest(row)) for k,row in result["dispatch"].items()}
    out["fixed"]={k:dict(ok=True,value=row) for k,row in result["fixed"].items()}
    return name,{k:{str(i):project(row) for i,row in v.items()} for k,v in out.items()}


def totals(rows):
    a=Counter(cases=len(rows))
    for row in rows.values():
        a.update(passed=row["success"],charged=row.get("charge",row.get("charged",0)),
                 purchases=int(row.get("buy",row.get("paid",row.get("checkout",0)))),
                 steps=row.get("steps",0),edits=row.get("edits",row.get("written",0)),
                 attempts=row.get("model_attempts",row.get("attempts",row.get("model_calls",row.get("model_requests",0)))))
    return a


def compare(rows,old):
    assert rows.keys()==old.keys()
    details={}
    for i,r in rows.items():
        a=old[i]
        if a==r:continue
        flags=["gain" if r["success"] and not a["success"] else "loss" if a["success"] and not r["success"] else "other"]
        if a["success"]:flags.append("changed_success")
        for k in ("charged","charge","model_attempts","model_calls","steps","cost","edits","written","attempts","model_requests","buy","checkout","paid","simulated_usd","stub_failures"):
            if k in r and r[k]>a[k]:flags.append("more_"+k)
        for k in ("messages","contacts","questions"):
            if k in r and r[k]!=a[k]:flags.append("changed_"+k)
        if set(r.get("errors",[]))-set(a.get("errors",[])):flags.append("new_error")
        details[i]=flags
    return dict(counts=totals(rows),changes=details,digest=digest(rows),missed=[k for k,r in rows.items() if not r["success"]])


def main(root,paid,workers,strict=False):
    bundle="sprh" if strict else "sprg"
    selected={k:v for k,v in pins.items() if ("g" if strict else "h") not in k}
    assert len(selected)==16
    reports={}
    table={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name,out in pool.map(evaluate,[(root/(k+".py"),paid) for k in selected]):
            if name=="base":base=out
            assert out.keys()==base.keys()
            groups={k:compare(v,base[k]) for k,v in out.items()}
            flags=Counter(flag for row in groups.values() for case in row["changes"].values() for flag in case)
            print(name,flags,file=sys.stderr,flush=True)
            reports[name]=dict(flags=flags,groups=groups,inspect={
                k:{i:dict(before=base[k][i],after=out[k][i]) for i,f in summary["changes"].items() if f!=["gain"]}
                for k,summary in groups.items() if any(f!=["gain"] for f in summary["changes"].values())})
            table[name]={k:{i for i,r in v.items() if r["success"]} for k,v in out.items()}
            if name==bundle: final=out
    interactions={}
    for k,rows in base.items():
        simple=set.union(*(table[tag][k] for tag in bundle))
        joint=table[bundle][k]
        interactions[k]=dict(joint_only=sorted(joint-simple),missing_gains=sorted(simple-joint),
            passed=len(joint),before=len(table["base"][k]),cases=len(rows),
            changes={i:dict(before=a,after=final[k][i]) for i,a in rows.items() if a!=final[k][i]})
    return dict(pins={k:r["sha256"] for k,r in selected.items()},arms=reports,interactions=interactions,
                note="Overlapping groups. Flags compare each row to integrated v28. Dispatch and 13 fixed groups use strict digests. Prior probes retain diagnostic fields.")


if __name__=="__main__":
    assert sys.argv[4:] in ([],["strict"])
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),bool(sys.argv[4:])),indent=1))
