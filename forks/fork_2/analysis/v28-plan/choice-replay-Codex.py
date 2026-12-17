"""Screen every archive for the old tool message and replay only the exposed histories."""
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE/"replay-Codex.py"))
R, I, M = (P[k] for k in ("R","I","M"))
TEXT = "Not sent: Required choice not presented. Check eligible options."


def archive(root, trials):
    version = root.parent.name.split("-")[1]
    result = []
    exposed = []
    for group in P["HISTORY"]:
        for source, ep, disk, rows in R["records"](version,root,group):
            rows.sort(key=lambda r:r["call"])
            assert [r["call"] for r in rows] == list(range(1,ep["inference_calls"]+1))
            result.append(ep["verdict"]["correct"])
            first = next((r["call"] for r in rows if any(m["role"]=="tool" and TEXT in str(m.get("content"))
                         for m in r["request"]["messages"])),None)
            if first is None:
                continue
            for clock in (False,True):
                native=R["replay"](source,ep,disk,rows,clock)
                if native["summary"]["exact"]:
                    break
            assert native["summary"]["exact"]
            report = dict(cell=group,task=ep["task"],first_exposure=first,win=bool(ep["verdict"]["correct"]))
            for label,path in trials.items():
                current=I["trace"](path,ep,disk,rows,clock,native["states"])
                current.pop("states",None)
                report[label]=current
            exposed.append(report)
    assert len(result)==74
    return dict(screened=len(result),wins=sum(result),exposed=exposed)


def main(work, roots):
    trials={"control":M["FROZEN"],"feedback":work/"feedback.py"}
    source=runpy.run_path(str(HERE/"choice-feedback-Codex.py"))["trial"](M["source"]())
    assert trials["feedback"].read_text()==source
    return dict(sources={k:P["sha"](v) for k,v in trials.items()},
                archives={root.parent.name.split("-")[1]:archive(root,trials) for root in roots})


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),map(Path,sys.argv[2:])),indent=2))
