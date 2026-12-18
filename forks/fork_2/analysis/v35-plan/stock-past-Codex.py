"""Replay all archived dispatch and restart panels with v34 as the comparator."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v34-plan"
T = runpy.run_path(str(OLD/"stock-Codex.py"))
PIN = runpy.run_path(str(HERE/"stock-Codex.py"))["PIN"]
C = T["C"]
V34 = json.loads((OLD/"stock-final-Codex.json").read_bytes())["arms"]["dcis"]


def run(args):
    paths = [Path(p) for p in args]
    pins = {p.stem:T["ARMS"]["pin"](p.read_bytes()) for p in paths}
    assert len(pins)==len(paths) and pins["base"]["sha256"]==PIN
    assert paths[0].stem=="base" and all(p["bytes"]<900000 for p in pins.values())
    result={}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for path, groups in pool.map(exercise,paths):
            arm = path.stem
            assert pins[arm]==T["ARMS"]["pin"](path.read_bytes())
            if arm=="base":
                base=groups
            info={}
            for name in ("archive","fresh","cross"):
                data = T["summarize"](groups[name],base[name],lambda _:0)
                data.pop("rows")
                if arm=="base":
                    assert data["sha256"]==V34[name]["sha256"],name
                info[name]=data
            prior=info["earlier"]={}
            for name,rows in groups["prior"].items():
                stats=C["T"]["measure"](rows,base["prior"][name])
                if arm=="base":
                    assert stats["sha256"]==V34["earlier"][name]["sha256"],name
                prior[name]=stats
            result[arm]=info
    return dict(pins=pins,arms=result)


def exercise(path):
    return T["exercise"](path)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,separators=(",",":")))
