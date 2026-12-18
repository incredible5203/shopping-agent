"""Recheck prior public histories and state digests with the same independent oracles."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
from functools import lru_cache

# Cache the compilation of deeply nested read-only fixture imports. Each
# run_path still executes in its own new namespace. Agents load separately.
if __name__=="__main__" and hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)

HERE=Path(__file__).resolve().parent
A=HERE.parent
E=A/"v46-plan"
P=runpy.run_path(str(A/"v45-plan/panels-Codex.py"))
C=runpy.run_path(str(E/"continuity-Codex.py"))
T=runpy.run_path(str(E/"transfer-Codex.py"))
read=lambda n:json.loads((E/(n+"-Codex.json")).read_bytes())


def study(job):
    name,path=job
    if name in ("products","optional"):
        return runpy.run_path(str(A/"v45-plan"/(name+"-Codex.py")))["run"](path)
    if name=="continuity":
        C["run"].__globals__["path"]=path
        return C["run"](name)
    if name=="exceptions":return T["test"](path)
    P["run"].__globals__.update(task=P["setup"](name),panel=name)
    return P["run"](path)


def execute(root,pins):
    selected=pins["selected"]
    paths=[root/(key+".py") for key in ("u47",selected)]
    for p in paths:assert sha256(p.read_bytes()).hexdigest()==pins["trials"][p.stem]["sha256"]
    previous=json.loads((A/"v47-plan/rechecked-Codex.json").read_bytes())
    report={}
    with ProcessPoolExecutor(6) as pool:
        names=["adjacent","pressure","cross","additional","fresh","challenge","consent","entry",
               "followup","trace","exceptions","continuity","products","optional","public","stores"]
        assert set(previous)==set(names)
        jobs={n:[pool.submit(study,(n,p)) for p in paths] for n in names}
        for name in names:
            a,b=[f.result() for f in jobs[name]]
            if name=="continuity":
                assert a==b==previous[name]
                report[name]=a
            else:
                x,y=map(P["stats"],(a,b))
                if name in ("products","optional"):
                    expected=previous[name][name]
                    assert {k:v for k,v in x.items() if k!="errors"}=={k:v for k,v in expected.items() if k!="totals"}
                else:assert x==previous[name]["after"],name
                report[name]=dict(before=x,after=y,delta=P["compare"](a,b),
                     resources=[[round(sum(P["counts"](v)[j] for v in rows.values()),7) for j in range(3)] for rows in (a,b)],
                     changed={i:[a[i],v] for i,v in b.items() if a[i]!=v})
            print(name,len(a),a==b,file=sys.stderr,flush=True)
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(execute(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())),sort_keys=True))
