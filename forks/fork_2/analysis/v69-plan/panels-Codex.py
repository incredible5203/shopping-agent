"""One change at a time, then the combined candidate on the same recorded inputs."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,hashlib
from concurrent.futures import ProcessPoolExecutor
P=Path("forks/fork_2/analysis/v68-plan")
load=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def compare(base,rows):
    assert set(base)==set(rows)
    changed={k:v for k,v in rows.items() if v!=base[k]}
    def keys(fn):return sorted(k for k in changed if fn(base[k],rows[k]))
    return dict(correct=sum(not v["errors"] for v in rows.values()),cases=len(rows),
        errors=Counter(x for y in rows.values() for x in y["errors"]),
        gain=keys(lambda a,b:a["errors"] and not b["errors"]),
        loss=keys(lambda a,b:b["errors"] and not a["errors"]),
        new=keys(lambda a,b:set(b["errors"])-set(a["errors"])),
        public=keys(lambda a,b:a.get("public",a)!=b.get("public",b)),
        digest=digest(rows),changes=changed)

def work(job):
    root,group,arms=job
    mod=load(group)
    prior=json.loads((P/(group+"-Codex.json")).read_bytes())
    db={}
    for arm in arms.split():
        if group=="permission":raw=mod["run"](root,arm,"normal")
        elif group=="joint":raw=mod["run"]((root,arm))
        else:raw=mod["run"](root,arm)
        if arm=="u68":
            control=prior if group=="senders" else prior["qd"]
            assert raw==control,group
        if group not in ("staging","postage"):raw={"main":raw}
        if arm=="u68":base=raw
        for key,d in raw.items():
            row=compare(base[key],d)
            db.setdefault(key,{})[arm]=row
            print(group,key,arm,row["correct"],len(row["gain"]),len(row["loss"]),len(row["new"]),len(row["public"]),file=sys.stderr,flush=True)
    return group,db

if __name__=="__main__":
    root=Path(sys.argv[1])
    target=sys.argv[2]
    jobs={"permission":"u68 h t ht c htc wide","joint":"u68 ht c htc v sxv","postage":"u68 ht c htc wide","staging":"u68 c htc wide","senders":"u68 s x sx sxv allshop"}
    if target=="htcbyn":jobs={k:"u68 b y by byn" if k=="senders" else "u68" for k in jobs}
    with ProcessPoolExecutor(4) as pool:
        out=dict(pool.map(work,[(root,g,arms+" "+target) for g,arms in jobs.items()]))
    print(json.dumps(out,sort_keys=True))
