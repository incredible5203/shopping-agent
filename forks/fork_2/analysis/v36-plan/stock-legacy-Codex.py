"""Replay the archived, adjacent and old post-event shops against a supplied candidate."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import runpy
import json
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"stock-Codex.py"))
OLD=runpy.run_path(str(S["PLAN"]/"stock-past-Codex.py"))
T,C=OLD["T"],OLD["C"]
SAVED=json.loads((S["PLAN"]/"stock-joint-past-Codex.json").read_bytes())["arms"]["qasec"]


def execute(path):
    return T["exercise"](path)


def run(paths):
    assert S["pin"](paths[0].read_bytes())["sha256"]==S["PIN"]
    out={}
    with ProcessPoolExecutor(max_workers=1 if len(paths)==2 else 2) as pool:
        for i,(path,data) in enumerate(pool.map(execute,paths)):
            if not i:
                base=data
            result=out[path.stem]=dict(pin=S["pin"](path.read_bytes()))
            for group in ("archive","fresh","cross"):
                r=result[group]=T["summarize"](data[group],base[group],lambda _:0)
                del r["rows"]
                if not i:
                    assert r["sha256"]==SAVED[group]["sha256"],group
            for group,rows in data["prior"].items():
                r=result["prior_"+group]=C["T"]["measure"](rows,base["prior"][group])
                if not i:
                    assert r["sha256"]==SAVED["earlier"][group]["sha256"],group
            for group,r in result.items():
                if group=="pin":
                    continue
                print(path.stem,group,r.get("passed",r.get("clean")),r.get("faults"),{
                    k:r[k][:6] for k in ("new","changed_success","more","lost_writes","lost") if r.get(k)},file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),sort_keys=True,separators=(",",":")))
