"""Supply exact pins to the existing paired runner, preserving its original assertions."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
BUILD=HERE.parent/"v28-build"


def main(candidate,work,paid,manifest):
    runner=runpy.run_path(str(OLD/"preservation-Codex.py"))
    read=runner["read"]
    pins=read(manifest)["trials"]
    reference=read(HERE.parent/"v28-integration/paired-Codex.json")["prior"]
    assert reference["tested"]==pins["base"]["sha256"]
    assert reference["results"]==read(BUILD/"preservation-Codex.json")["results"]
    def inputs(path):
        if path==BUILD/"preservation-Codex.json":return reference
        data=read(path)
        if path==OLD/"source-Codex.json":
            data["trials"]["scr"]=pins[candidate.stem]
        return data
    runner["run"].__globals__["read"]=inputs
    return runner["run"](candidate,work,paid)


if __name__=="__main__":
    print(json.dumps(main(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
