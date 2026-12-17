"""Replay each archived source first. Never give a trial a continuation past a mismatch."""
from pathlib import Path
import runpy, json, sys

HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE.parent/"v28-plan/replay-Codex.py"))
READ=OLD["read"]
S=runpy.run_path(str(HERE/"sources-Codex.py"))


def group(job):
    return OLD["group"](job)


def replay(root,pins,labels,archives,workers):
    g=OLD["main"].__globals__
    g["group"]=group
    g["HISTORY"]=READ(HERE.parent/"v29-paid/results-Codex.json")["cells"]
    g["VERSION"]=("v24","v25","v26","v27","v29")
    g["R"]["PLAN"]["HISTORY"]=g["HISTORY"]
    g["M"]=dict(g["M"], FROZEN=S["FORK"]/"agent_v29.py", PIN=S["PIN"])
    assert pins["control"]==S["PIN"]
    for k in labels:
        assert OLD["sha"](root/(k+".py"))==pins["trials"][k]["sha256"]
    assert len(labels)==len(set(labels)) and "control" not in labels
    result=OLD["main"](root,labels,archives,workers)
    for version,summary in result["results"].items():
        assert summary["totals"]["control"]["cases"]==74
        if version=="v29":assert summary["totals"]["control"]["complete"]==74
    return result


if __name__=="__main__":
    root,pins=Path(sys.argv[1]),READ(Path(sys.argv[2]))
    labels=sys.argv[3].split(",")
    print(json.dumps(replay(root,pins,labels,list(map(Path,sys.argv[5:])),int(sys.argv[4])),indent=1))
