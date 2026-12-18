"""Invoke existing comparisons with v34 as the control, preserving the original grading."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v34-plan"
load=lambda n,folder=OLD:runpy.run_path(str(folder/(n+"-Codex.py")))
read=lambda n:json.loads((OLD/(n+"-Codex.json")).read_bytes())
PIN="8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
SELECTED="qasec"


def group(job):
    return original(job)


def eval_group(job):
    return matrix["execute"](job)


def run(mode,root,pins,*args):
    global original,matrix
    selected=root/(SELECTED+".py")
    assert pins["control"]==PIN and pins["trials"]["base"]["sha256"]==PIN
    for name,p in pins["trials"].items():
        raw=(root/(name+".py")).read_bytes()
        assert sha256(raw).hexdigest()==p["sha256"] and len(raw)==p["bytes"]<900000
    if mode=="build":
        return load("checks")["build"](selected)
    if mode=="replay":
        mod=load("replay",HERE.parent/"v33-plan")
        original=mod["group"]
        mod["replay"].__globals__["group"]=group
        mod["S"]["PIN"]=PIN
        return mod["replay"](root,pins,args[0].split(","),list(map(Path,args[2:])),int(args[1]))
    if mode=="matrix":
        matrix=load("matrix")
        before=read("matrix")
        oracle=dict(before["groups"],**before["arms"]["dcis"]["changes"])
        tasks=[]
        for name in args[0].split(","):
            path=root/(("v34" if name=="base" else name)+".py")
            tasks.append((path,Path(args[2]),pins["trials"][name]))
        results={}
        with ProcessPoolExecutor(int(args[1])) as pool:
            for name,rows in pool.map(eval_group,tasks):
                if name=="v34":
                    name,base="base",rows
                assert rows.keys()==base.keys()==oracle.keys()
                p={k:matrix["M"]["compare"](v,base[k]) for k,v in rows.items()}
                if name=="base":
                    for k,v in p.items():
                        assert v["signature"]==oracle[k]["signature"] and v["after"]==oracle[k]["after"]
                flags={n:sum(len(v[n]) for v in p.values()) for n in
                       ("gains","losses","changed_success","increases","changed_contacts")}
                results[name]=dict(flags=flags,passed=sum(v["after"] for v in p.values()),
                    sha256=pins["trials"][name]["sha256"],changes={k:v for k,v in p.items() if v["signature"]!=oracle[k]["signature"]})
                print(name,flags,file=sys.stderr,flush=True)
        return dict(control=PIN,cases=sum(v["cases"] for v in oracle.values()),arms=results)
    if mode=="preserve":
        mod=load("preserve")
        return preserve(mod,root,pins)
    if mode=="paired":
        old=runpy.run_path(str(HERE.parent/"v28-followup/preservation-Codex.py"))
        ref=read("paired")["prior"]
        assert ref["tested"]==PIN
        def inputs(path):
            if path==HERE.parent/"v28-build/preservation-Codex.json":return ref
            data=json.loads(path.read_bytes())
            if path==HERE.parent/"v28-followup/source-Codex.json":data["trials"]["scr"]=pins["trials"][SELECTED]
            return data
        old["run"].__globals__["read"]=inputs
        return old["run"](selected,*[Path(a).resolve() for a in args])
    raise ValueError(mode)


def preserve(mod,root,pins):
    expected=read("preserve")["arms"]["dcis"]["groups"]
    out={}
    for arm in ("base",SELECTED):
        groups=mod["run"](root/(arm+".py"))
        if arm=="base":base=groups
        assert groups.keys()==base.keys()==expected.keys()
        report={}
        for group,rows in groups.items():
            assert rows.keys()==base[group].keys()
            digest=mod["digest"](rows)
            if arm=="base":assert digest==expected[group]["sha256"]
            delta={k:dict(before=base[group][k],after=v) for k,v in rows.items() if base[group][k]!=v}
            report[group]=dict(cases=len(rows),sha256=digest,changes=delta)
        out[arm]=dict(pin=pins["trials"][arm],groups=report)
    return dict(arms=out)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve(),json.loads(Path(sys.argv[3]).read_bytes()),*sys.argv[4:]),indent=1))
