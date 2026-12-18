"""Cross the complete change set and all rollback subsets on four acquired store panels."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v38-plan"
BUILD=HERE.parent/"v38-build"
load=lambda root,n:runpy.run_path(str(root/(n+"-Codex.py")))
read=lambda root,n:json.loads((root/(n+"-Codex.json")).read_bytes())
P,C=load(OLD,"panels"),load(OLD,"challenge")
S,Q=load(BUILD,"stores"),load(BUILD,"sequence")
D=P["digest"]


def run(path):
    out={}
    for prefix,groups in (("freeze",S["play"](path)),("prior",P["run_job"](path)[1]),
                         ("challenge",C["run_job"](path)[1]),("chain",dict(sequence=Q["run"](path)))):
        out.update({prefix+"/"+k:v for k,v in groups.items()})
    return out


def references():
    refs={}
    for group,folder,name in (("freeze",BUILD,"stores"),("chain",BUILD,"sequence"),
                              ("prior",OLD,"panels"),("challenge",OLD,"challenge")):
        for k,r in read(folder,name)["arms"]["qemw"]["groups"].items():
            refs[group+"/"+k]=r["digest"]
    return refs


def compare(paths,runner,expected=None,subset=True):
    data,arms,records,edges={},{},{},{}
    with ProcessPoolExecutor(3) as pool:
        for p,groups in zip(paths,pool.map(runner,paths)):
            name=p.stem
            data[name]=groups
            if len(data)==1:
                base=groups
                if expected:assert {k:D(v) for k,v in groups.items()}==expected
            rows=arms[name]=dict(sha256=sha256(p.read_bytes()).hexdigest(),groups={})
            for g,items in groups.items():
                first=base[g]
                stats=rows["groups"][g]=P["compare"](first,items)
                stats["refs"]={}
                for k,v in items.items():
                    if v==first[k] and (expected or groups is not base):continue
                    h=D(v)[:20]
                    assert records.setdefault(h,v)==v
                    stats["refs"][k]=h
    if subset:
        def parts(t):return set() if t=="room" else set(t)
        assert base==data["room"]
        for t,a in data.items():
            for u,b in data.items():
                diff=parts(u)-parts(t)
                if "u38" in (t,u) or not parts(t)<parts(u) or len(diff)!=1:continue
                results={g:P["compare"](a[g],b[g]) for g in a}
                bad={}
                for g,r in results.items():
                    f={k:r[k] for k in ("added","lost","protected","contacts") if r[k]}
                    more=sorted(set(r["increased"])-set(r["gains"]))
                    if more:f["more"]=more
                    if f:bad[g]=f
                edges[t+"+"+next(iter(diff))]=dict(gains=sum(len(r["gains"]) for r in results.values()),faults=bad)
        assert len(edges)==32
    return dict(arms=arms,records=records,edges=edges)


def files(root,manifest):
    pins=json.loads(manifest.read_bytes())["trials"]
    paths=[root/(k+".py") for k in pins if k!="base"]
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v38.py").read_bytes()
    assert all(sha256(p.read_bytes()).hexdigest()==pins[p.stem]["sha256"] for p in paths)
    return paths


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(files(*map(Path,sys.argv[1:])),run,references()),indent=1))
