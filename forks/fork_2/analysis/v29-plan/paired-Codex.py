"""Invoke the old preservation tests with the v28 reference and exact disposable source pins."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
BUILD=HERE.parent/"v28-build"


def run(candidate,work,paid):
    runner=runpy.run_path(str(OLD/"preservation-Codex.py"))
    read=runner["read"]
    pins=read(HERE/"budget-Codex.json")["trials"]
    pins.update(read(HERE/"selection-Codex.json")["trials"])
    pins["t"]=read(HERE/"sources-Codex.json")["trials"]["t"]
    name=candidate.stem
    assert name in ("all","basket","rights","amount","full","limited","prior","t")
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
