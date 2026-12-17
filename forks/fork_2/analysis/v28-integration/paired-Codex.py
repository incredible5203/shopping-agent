"""Supply only the candidate identity to the existing preservation oracle."""
import json, runpy, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
source=runpy.run_path(str(HERE/"source-Codex.py"))


def run(candidate,paid,scratch):
    expected=source["PINS"][candidate.stem]
    entry=source["snapshot"](candidate.read_text())
    assert entry["sha256"]==expected and entry["room"]>0
    runner=runpy.run_path(str(OLD/"preservation-Codex.py"))
    read=runner["read"]
    def pinned(path):
        data=read(path)
        if path==OLD/"source-Codex.json":
            assert data["trials"]["scr"]==source["trial"]["control"]["trials"]["scr"]
            data["trials"]["scr"]=entry
        return data
    runner["run"].__globals__["read"]=pinned
    return runner["run"](candidate,scratch,paid)


if __name__=="__main__":
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
