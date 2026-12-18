"""Recheck every v39 store outcome before crossing the proposed changes."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v39-plan"
BUILD=HERE.parent/"v39-build"


def runner(path):
    return study["run"](path)


def check(name,root,manifest):
    global study
    folder=BUILD if name=="stores" else OLD
    study=runpy.run_path(str(folder/(name+"-Codex.py")))
    compare=(study if name=="cross" else study["X"])["compare"]
    prior=json.loads((folder/(name+"-Codex.json")).read_bytes())["arms"]["vote"]
    expected={k:v["digest"] for k,v in prior["groups"].items()}
    pins=json.loads(manifest.read_bytes())["trials"]
    paths=[root/(k+".py") for k in pins if k!="base"]
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v39.py").read_bytes()
    assert all(sha256(p.read_bytes()).hexdigest()==pins[p.stem]["sha256"] for p in paths)
    if name=="pressure":paths=[paths[0],paths[-1]]
    return compare(paths,runner,expected,subset=name!="pressure")


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(check(sys.argv[1],*map(Path,sys.argv[2:])),indent=1))
