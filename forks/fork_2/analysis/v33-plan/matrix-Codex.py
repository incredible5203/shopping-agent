"""Preserve the historical v28 'base' assertions and verify v29–v32 before comparison."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json, runpy, sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE.parent/"v29-plan/matrix-Codex.py"))
READ=lambda path:json.loads(path.read_bytes())
BUILD=HERE.parent/"v29-build"


def run(job):
    path,_,pin=job
    assert sha256(path.read_bytes()).hexdigest()==pin["sha256"]
    return M["evaluate"](job)


def main(root,paid,manifest):
    pins=READ(manifest)["trials"]
    prior=READ(BUILD/"matrix-Codex.json")["arms"]
    old=READ(BUILD/"sources-Codex.json")["trials"]["base"]
    v30=READ(HERE.parent/"v30-plan/matrix-Codex.json")["arms"]["ac"]
    v31=READ(HERE.parent/"v31-plan/matrix-Codex.json")["arms"]["dpt"]
    frozen=READ(HERE.parent/"v31-plan/sources-Codex.json")["trials"]["base"]
    v32=READ(HERE.parent/"v32-plan/matrix-Codex.json")["arms"]["dtos"]
    assert pins["base"]["sha256"]==v32["sha256"]
    working=READ(HERE.parent/"v32-plan/sources-Codex.json")["trials"]["base"]
    with TemporaryDirectory() as temp:
        path=Path(temp)
        (path/"base.py").write_bytes((HERE.parents[1]/"agent_v28.py").read_bytes())
        (path/"v29.py").write_bytes((HERE.parents[1]/"agent_v29.py").read_bytes())
        (path/"v30.py").write_bytes((HERE.parents[1]/"agent_v30.py").read_bytes())
        (path/"v31.py").write_bytes(runpy.run_path(str(HERE.parent/"v32-plan/sources-Codex.py"))["base"]().encode())
        (path/"v32.py").write_bytes((root/"base.py").read_bytes())
        v29=READ(HERE.parent/"v30-plan/sources-Codex.json")["trials"]["base"]
        jobs=[(path/"base.py",paid,old),(path/"v29.py",paid,v29),(path/"v30.py",paid,frozen),(path/"v31.py",paid,working),(path/"v32.py",paid,pins["base"])]
        jobs += [(root/(k+".py"),paid,p) for k,p in pins.items() if k!="base"]
        results={}
        with ProcessPoolExecutor(4) as pool:
            for name,data in pool.map(run,jobs):
                if name=="base":
                    historical=data
                    continue
                if name=="v29":
                    base=data
                    assert prior["narrow"]["groups"]=={k:M["compare"](v,historical[k]) for k,v in base.items()}
                    continue
                if name=="v30":
                    assert v30["groups"]=={k:M["compare"](v,base[k]) for k,v in data.items()}
                    base=data
                    continue
                if name=="v31":
                    assert v31["groups"]=={k:M["compare"](v,base[k]) for k,v in data.items()}
                    base=data
                    continue
                if name=="v32":
                    assert v32["groups"]=={k:M["compare"](v,base[k]) for k,v in data.items()}
                    base=data
                    name="base"
                assert data.keys()==base.keys()
                groups={k:M["compare"](v,base[k]) for k,v in data.items()}
                flags={f:sum(len(r[f]) for r in groups.values()) for f in
                       ("gains","losses","changed_success","increases","changed_contacts")}
                results[name]=dict(sha256=pins[name]["sha256"],flags=flags,groups=groups)
                print(name,flags,file=sys.stderr,flush=True)
    return dict(historical=old["sha256"],v29_reproduced=True,v30_reproduced=True,v31_reproduced=True,v32_reproduced=True,arms=results)


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
