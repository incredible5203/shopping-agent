"""Re-run three earlier control grids with their original instructions and v34 as baseline."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v34-plan"
PIN = runpy.run_path(str(HERE/"stock-Codex.py"))["PIN"]


def run(args):
    control=Path(args[0])
    assert sha256(control.read_bytes()).hexdigest()==PIN and control.stem=="base"
    result={}
    for kind in ("budget","language","binding"):
        module=runpy.run_path(str(OLD/f"stock-{kind}-Codex.py"))
        module["arms"]["BASE"]=control
        trial=module["main"](args[1:])
        suffix="" if kind=="budget" else "-final"
        old=json.loads((OLD/f"stock-{kind}{suffix}-Codex.json").read_bytes())
        ref=old["arms"]["dcis"]
        assert ref["pin"]==trial["arms"]["base"]["pin"]
        assert ref["rows"].keys()==trial["arms"]["base"]["rows"].keys()
        for key,i in ref["rows"].items():
            rec=trial["records"][trial["arms"]["base"]["rows"][key]]
            assert json.loads(json.dumps(rec))==old["records"][i],(kind,key)
        result[kind]=trial
        for arm,info in trial["arms"].items():
            info["faults"]=dict(Counter(f for i in info["rows"].values() for f in trial["records"][i]["faults"]))
            print(kind,arm,info.get("passes",info.get("clean")),len(info["new"]),len(info["changed_success"]),file=sys.stderr,flush=True)
    return result


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,separators=(",",":")))
