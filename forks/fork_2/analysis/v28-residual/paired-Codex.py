"""Keep the five historical corrections fixed and compare both integrated v28 shelf states."""
import json,runpy,sys
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
BUILD=HERE.parent/"v28-build"


def run(candidate,work,paid):
    runner=runpy.run_path(str(OLD/"preservation-Codex.py"))
    read=runner["read"]
    pins=read(HERE/"approval-Codex.json")["trials"]
    pins.update(read(HERE/"refine-Codex.json")["trials"])
    name=candidate.stem
    assert name in ("sprh","itv")
    reference=read(HERE.parent/"v28-integration/paired-Codex.json")["prior"]
    assert sha256(candidate.read_bytes()).hexdigest()==pins[name]["sha256"]
    assert reference["tested"]==pins["base"]["sha256"]
    assert reference["results"]==read(BUILD/"preservation-Codex.json")["results"]
    def inputs(path):
        if path==BUILD/"preservation-Codex.json":
            return reference
        data=read(path)
        if path==OLD/"source-Codex.json":
            data["trials"]["scr"]=pins[name]
        return data
    runner["run"].__globals__["read"]=inputs
    return runner["run"](candidate,work,paid)


if __name__=="__main__":
    print(json.dumps(run(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
