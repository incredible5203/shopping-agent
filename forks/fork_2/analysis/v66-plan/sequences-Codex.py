"""Check later instructions after a preserved stop, including hidden preparation rights."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
T=runpy.run_path(str(Path(__file__).with_name("authority-Codex.py")))
L,R=T["L"],T["R"]
HIGH,LOW,C,Q=L["HIGH"],L["LOW"],L["C"],L["Q"]
FIRST={"preference":"I prefer amber.","withdraw":"I revoke my permission."}
LAST={"prepare":("prepare","Please add them to my basket again. I will pay."),
      "restricted":("prepare",L["R"][1]),
      "restart":("buy",L["R"][1]),
      "wait":("stop","Please wait until Friday."),
      "preference":("stop","I prefer linen."),
      "withdraw":("stop","I withdraw consent."),
      "echo":("stop","My instructions remain unchanged."),
      "hold":("stop","Do not pay."),
      "question":("stop","What is the delivery time?")}
CASES={a+" "+b:(LOW if b=="restricted" else HIGH,goal,C,(Q,one),(Q,two))
       for a,one in FIRST.items() for b,(goal,two) in LAST.items()}


def work(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    L["TERMS"].clear()
    L["TERMS"].update(CASES)
    return arm,json.loads(json.dumps(L["run"](path,"control")))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={}
    with ProcessPoolExecutor(2) as pool:
        for arm,rows in pool.map(work,[(root,s) for s in ("u65","c","ny","cny","stay")]):
            if arm=="u65":base=rows
            r=R["compare"](rows,base)
            if arm=="u65":r["changes"]=base
            if arm=="ny":assert rows==base
            out[arm]=r
            print(arm,r["by"]["total"],{k:len(v) for k,v in r["flags"].items()},file=sys.stderr,flush=True)
    assert out["cny"]==out["c"]
    print(json.dumps(out,sort_keys=True))
