"""Replay the v35 post-stock trivet panel, preserving each actual post-event write."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"stock-Codex.py"))
T=runpy.run_path(str(S["BUILT"]/"stock-Codex.py"))
ARCHIVE=json.loads((S["BUILT"]/"stock-Codex.json").read_bytes())


def execute(path):
    return path,T["play"](path)


def run(paths):
    base={k:ARCHIVE["records"][n] for k,n in ARCHIVE["arms"]["v35"]["rows"].items()}
    assert S["pin"](paths[0].read_bytes())["sha256"]==S["PIN"]
    out={}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for i,(path,rows) in enumerate(pool.map(execute,paths)):
            if not i:
                assert rows==base
            arm=out[path.stem]=T["summarize"](rows,base)
            arm["pin"]=S["pin"](path.read_bytes())
            arm["changed_rows"]={k:rows[k] for k in arm["changed"]}
            print(path.stem,arm["clean"],arm["faults"],len(arm["new"]),len(arm["lost_write"]),
                  len(arm["protected_changed"]),len(arm["more"]),file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),sort_keys=True,separators=(",",":")))
