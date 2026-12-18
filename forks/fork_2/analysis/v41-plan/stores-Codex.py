"""Compare every subset against the unmodified agents and existing independent expectations."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,json,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v40-plan"
BUILD=HERE.parent/"v40-build"
load=lambda p:json.loads(p.read_bytes())


def study(name):
    if name=="additional":
        s=runpy.run_path(str(BUILD/"stores-Codex.py"))
        s["run"].__globals__["inputs"]=dict(permission=s["permissions"](),wrapping=s["wrapping"](),
            events=s["events"](),owners=s["selections"](),entry=s["public"]())
        return s["run"],s["X"],BUILD
    if name=="adjacent":
        s=runpy.run_path(str(OLD/"adjacent-Codex.py"))
        s["run"].__globals__["tests"]=s["patterns"]()
        return s["run"],s["T"]["X"],OLD
    root=HERE.parent/("v39-build" if name=="stores" else "v39-plan")
    s=runpy.run_path(str(root/(name+"-Codex.py")))
    return s["run"],s if name=="cross" else s["X"],OLD


def job(path):
    return runner(path)


def main(root,manifest,names):
    global runner
    pins=load(manifest)
    trials=pins["trials"]
    records={}
    out={}
    for name in names:
        runner,X,folder=study(name)
        prior=load(folder/(name+"-Codex.json"))["arms"]["rqev"]["groups"]
        compare=X["P"]["compare"]
        digest=X["D"]
        keys=[k for k in trials if k not in ("base","x")]
        if name!="additional":keys=["u40",pins["selected"],pins["selected"]+"a"]
        paths=[root/(k+".py") for k in keys]
        assert all(sha256(p.read_bytes()).hexdigest()==trials[p.stem]["sha256"] for p in paths)
        arms={}
        def ref(v):
            h=digest(v)[:20]
            assert records.setdefault(h,v)==v
            return h
        groups={}
        with ProcessPoolExecutor(4) as pool:
            for k,trial in zip(keys,pool.map(job,paths)):
                if k=="u40":
                    base=trial
                    assert base.keys()==prior.keys()
                    for g,v in base.items():assert digest(v)==prior[g]["digest"],(name,g)
                groups[k]=trial
                summary=arms[k]={}
                for g,v in trial.items():
                    r=summary[g]=compare(base[g],v)
                    r["changed"]={i:[ref(base[g][i]),ref(row)] for i,row in v.items() if row!=base[g][i]}
                    if k!="u40" and not r["changed"]:summary[g]=dict(same=True)
        edges={}
        if name=="additional":
            for k,v in groups.items():
                if k=="u40":continue
                for c in k:
                    p=k.replace(c,"") or "u40"
                    if p not in groups:continue
                    gains=0
                    issues={}
                    for g,rows in v.items():
                        change=compare(groups[p][g],rows)
                        gains+=len(change["gains"])
                        errors={s:change[s] for s in ("added","lost","protected","contacts") if change[s]}
                        extra=sorted(set(change["increased"])-set(change["gains"]))
                        if extra:errors["extra"]=extra
                        if errors:issues[g]=errors
                    edges[p+"+"+c]=dict(gains=gains,issues=issues)
            assert len(edges)>=80
        out[name]=dict(arms=arms,edges=edges)
    print(json.dumps(dict(panels=out,records=records),sort_keys=True))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
