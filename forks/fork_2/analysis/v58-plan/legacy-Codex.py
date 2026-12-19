"""Recheck earlier histories on a candidate with no changed catalog logic."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy

A=Path("forks/fork_2/analysis")
P=A/"v57-plan"
load=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
read=lambda k,folder=P:json.loads((folder/(k+"-Codex.json")).read_bytes())
S=load("stores")
X=runpy.run_path(str(Path(__file__).with_name("paths-Codex.py")))
I=X["I"]
H=S["H"]


def run(job):
    root,arm,scope=job
    path=root/"arms"/(arm+".py")
    signature=json.loads((root/"sources.json").read_bytes())["trials"][arm]
    assert sha256(path.read_bytes()).hexdigest()==signature["sha256"]
    if scope=="music":
        ref=read("independent",A/"v57-build")
        base=ref["control"]|ref["changes"]
        rows=I["store"](path)
        out=X["compare"](rows,base)
        stages=I["procedure"](path)
        assert stages==ref["procedure"]
        return scope,dict(out,stages=H(stages))
    if scope=="review":
        t=X["T"]
        pair=X["F"]["load"](str(path))
        observed={f"{m}/{p}/{v}":t["one"](pair,m,p,v) for m,p,v in product(("negative","upper","compatible"),
               ("local","action","again","correct","view","unchanged"),("early","late","none"))}
        raw=read("trace")
        assert observed==raw["u56"]|raw["kp"]
        z=load("refresh")
        checks={f"{k}/{v}/{r}":z["shift"](pair,k,v,r) for k,v,r in product(
                ("arrival","remove","repeat","replace","reset","repaired"),("not twill","Not twill","twill"),("yes","no"))}
        assert checks==read("refresh")["kp/base"]["rows"]
        return scope,dict(path=H(observed),cases=len(observed),refresh=H(checks),timings=len(checks))
    if scope=="choices":
        m=load("reading")
        ref=read("reading")
        rows=m["run"](root,arm,False)
        current=ref["u56"]["rows"]|ref["kp"]["rows"]
        assert rows==current
        return scope,dict(cases=len(rows),digest=H(rows))
    table=read("stores")
    original=table["u56"][scope]
    source=original["changes"] if scope=="cloth" else S["S"]["reference"](scope)
    assert H(source)==original["sha256"]
    alt=table["kp"].get(scope,original)
    truth=source|alt["changes"]
    assert H(truth)==alt["sha256"]
    rows=S["run"](job)[2]
    rep=X["compare"](rows,truth)
    return scope,dict(rep,before=H(truth),after=H(rows))


def main(root,arm):
    labels=("music","cloth","workshop","choices","travel","office","garden","cart","review")
    with ProcessPoolExecutor(4) as pool:
        out={}
        for k,r in pool.map(run,[(root,arm,t) for t in labels]):
            print(k,r.get("by",{}).get("total"),file=sys.stderr,flush=True)
            out[k]=r
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
