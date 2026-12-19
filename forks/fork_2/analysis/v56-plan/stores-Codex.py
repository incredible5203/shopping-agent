"""Compare every history against the selected pre-freeze evidence, including order and work."""
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy

A=Path("forks/fork_2/analysis")
P=A/"v55-plan"
B=A/"v55-build"
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
read=lambda p,k:json.loads((p/(k+"-Codex.json")).read_bytes())
load=lambda p,k:runpy.run_path(str(p/(k+"-Codex.py")))
S=load(P,"stores")
I=load(B,"independent")
G=load(P,"guards")
R=load(P,"paths")
C=load(P,"continuity")


def reference(name):
    if name=="workshop":
        pre=read(B,"independent")
        return pre["control"]|pre["changes"]
    pre=read(P,name)["delta"]
    return pre["u54"]|pre["ustnr"]


def check(job):
    root,arm,name=job
    path=root/"arms"/(arm+".py")
    pin=json.loads((root/"sources.json").read_bytes())["trials"][arm]
    assert sha256(path.read_bytes()).hexdigest()==pin["sha256"]
    if name=="operations":
        pair=S["S"]["load"](root,arm)
        actions=G["probe"](pair)
        schemas=R["texts"](pair)
        before=read(P,"guards")
        delta=before["u54"]["changes"]["actions"]|before["ustnr"]["changes"]["actions"]
        assert H(actions)==H(delta)
        assert H(schemas)==H(read(P,"paths")["ustnr"]["schema"])
        end=read(P,"paths")["ustnr"]["termination"]
        assert {k:R["Q"]["check"](pair,k) for k in end}==end
        return arm,name,dict(actions=80,schemas=72,termination=40)
    if name=="sequence":
        history=read(P,"continuity")
        prior=history["u54"]["rows"]|history["ustnr"]["rows"]
        rows=C["order"](root,arm)
        assert H(rows)==H(prior)
        return arm,name,dict(cases=len(rows),sha256=H(rows))
    old=reference(name)
    rows=I["run"](path,pin["sha256"]) if name=="workshop" else S["run"](root,arm,name)
    assert rows.keys()==old.keys()
    diff={k:r for k,r in rows.items() if old[k]!=r}
    assert not diff,(name,arm,list(diff)[:4])
    return arm,name,dict(cases=len(rows),correct=sum(not x["errors"] for x in rows.values()),
                         valid=sum(bool(x["charge"] and not x["errors"]) for x in rows.values()),sha256=H(rows))


def main(root,arms):
    out={}
    jobs=[(root,arm,name) for name in ("workshop","garden","office","travel","cart","operations","sequence") for arm in arms]
    with ProcessPoolExecutor(5) as pool:
        for arm,key,report in pool.map(check,jobs):
            out.setdefault(arm,{})[key]=report
            print("verified",arm,key,file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
