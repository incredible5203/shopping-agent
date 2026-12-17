"""Compare every subset of e, p, c, t on fixed old and new fixtures, plus the preceding u bridge."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-residual"
load=lambda n,d=HERE:runpy.run_path(str(d/(n+"-Codex.py")))
read=lambda n,d=HERE:json.loads((d/(n+"-Codex.json")).read_bytes())
C=load("cross",OLD)
E,P=load("edit-check"),load("price-check")
digest=C["digest"]


def evaluate(job):
    path,paid,pin=job
    name=path.stem
    C["pins"][name]=pin
    _,out=C["evaluate"]((path,paid))
    for k,data in E["replay"](path.read_text()).items():
        out["edit."+k]={i:C["project"](r) for i,r in data.items()}
    agent=P["A"]["F"]["load"](str(path))
    for group,specs in (("approval",P["B"]["cases"]()),("fresh",P["fresh"]()),
                        ("adverse",P["F"]["adverse"]()),("sequence",P["S"]["scenarios"]())):
        out["amount."+group]={f"{k}/{int(m)}/{t}":C["project"](P["A"]["execute"](agent,s,m,t))
            for (k,s),m,t in product(specs.items(),(False,True),("direct","finish"))}
    if name=="base":
        for k,r in read("strict",OLD)["arms"]["base"]["groups"].items():
            assert digest(out[k])==r["digest"],k
    return name,out


def compare(current,ref):
    assert ref.keys()==current.keys()
    details={}
    gains=[]
    losses=[]
    changed=[]
    increases=[]
    messages=[]
    for i,r in current.items():
        prev=ref[i]
        if prev==r:continue
        if prev["success"]:
            changed.append(i)
            if not r["success"]:losses.append(i)
        elif r["success"]:gains.append(i)
        for k in ("steps","edits","written","writes","model_attempts","model_calls","cost","simulated_usd",
                  "charged","charge","model_requests","attempts","stub_failures","checkout","buy","paid"):
            if k in r and isinstance(r[k],(int,float)) and r[k]>prev[k]:increases.append([i,k,prev[k],r[k]])
        if any(r.get(k)!=prev.get(k) for k in ("contacts","messages","questions")):messages.append(i)
        if i not in gains or i in messages or (increases and increases[-1][0]==i):
            details[i]=dict(before=prev,after=r)
    return dict(cases=len(current),before=sum(r["success"] for r in ref.values()),
                after=sum(r["success"] for r in current.values()),gains=gains,losses=losses,
                changed_success=changed,increases=increases,changed_contacts=messages,
                remaining=[i for i,r in current.items() if not r["success"]],details=details,signature=digest(current))


def main(root,paid,workers,manifest):
    pins=json.loads(manifest.read_bytes())["trials"]
    data={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name,rows in pool.map(evaluate,[(root/(k+".py"),paid,v) for k,v in pins.items()]):
            if name=="base":base=rows
            assert rows.keys()==base.keys()
            results={k:compare(r,base[k]) for k,r in rows.items()}
            flags={f:sum(len(v[f]) for v in results.values()) for f in
                   ("gains","losses","changed_success","increases","changed_contacts")}
            data[name]=dict(sha256=pins[name]["sha256"],flags=flags,groups=results)
            print(name,flags,file=sys.stderr,flush=True)
    effects={}
    for name in data:
        if name in ("base","e","p","c","t","u"):continue
        if not set(name)<=set(data):continue
        interaction={}
        for key,row in data[name]["groups"].items():
            gains=set().union(*(set(data[x]["groups"][key]["gains"]) for x in name))
            actual=set(row["gains"])
            if gains!=actual:interaction[key]=dict(joint=sorted(actual-gains),dropped=sorted(gains-actual))
        effects[name]=interaction
    return dict(arms=data,interactions=effects,note="Overlapping tests. A result without a passing flag is retained under the original error oracle. Inspect changed successes individually.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),Path(sys.argv[4])),indent=1))
