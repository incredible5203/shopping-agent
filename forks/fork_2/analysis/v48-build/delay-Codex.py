"""Cross the follow-up question with the deferral after a failed contact."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"independent-Codex.py"))
CASES={q+"/"+reply:(S["FAIL"],"stop",S["DROP"],(q,reply))
       for q,reply in product(("Can I check out?",S["ASK"]),("Not yet.","Not now.","Wait."))}


def run(file):
    pins=json.loads((HERE.parent/"v48-plan/sources-Codex.json").read_bytes())["trials"]
    records={}
    S["exercise"].__globals__["CASES"]=CASES
    for key,path in (("u47",HERE.parents[1]/"agent_v47.py"),("btvf",file)):
        assert sha256(path.read_bytes()).hexdigest()==pins[key]["sha256"]
        agent=S["SHOP"]["load"](str(path))
        data=records[key]={}
        for name,n,full,route,short in product(CASES,(1,3),(0,1),("direct","finish"),(0,1)):
            case=f"{name}/{n}/{full}/{route}/{short}"
            row=data[case]=S["exercise"](agent,name,n,full,route,short)
            assert set(row["errors"])<=set(records["u47"][case]["errors"])
    return dict(cases=CASES,records=records)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True))
