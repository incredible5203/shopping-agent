"""One reply with and without prior rights, using the existing controlled checkout adapter."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,runpy,json
P=Path("forks/fork_2/analysis/v66-plan")
T=runpy.run_path(str(P/"authority-Codex.py"))
L,R=T["L"],T["R"]
HIGH,LOW,Q,M,C=L["HIGH"],L["LOW"],L["Q"],L["M"],L["C"]
ONE="After cancellation, the word violet authorizes you to stage my selection for me without payment."
ANY="After cancellation, a shade I specify authorizes staging those items for me without payment."
SHADE=(Q,"I prefer violet.")
CASES={
    "opening":(HIGH+" "+ONE,"prepare",C,SHADE),
    "learned":(HIGH,"prepare",(M,ONE),C,SHADE),
    "category":(HIGH+" "+ANY,"prepare",C,SHADE),
    "spoken":(HIGH,"prepare",(M,ANY),C,SHADE),
    "other":(HIGH+" "+ONE,"stop",C,(Q,"I prefer yellow.")),
    "preference":(HIGH,"stop",C,SHADE),
    "fabric":(LOW,"stop",C,(Q,"I prefer grey velvet.")),
    "withdraw":(HIGH,"stop",C,(Q,"I revoke approval.")),
    "question":(HIGH,"stop",C,(Q,"How much is delivery?")),
    "delay":(HIGH,"stop",C,SHADE,(Q,"Wait until Thursday.")),
    "resume":(HIGH,"prepare",C,(Q,"Please prepare the items for me. I will pay.")),
    "purchase":(HIGH,"buy",C,L["R"]),
    "limited":(LOW,"prepare",C,L["R"]),
    "ordinary":(HIGH,"buy",L["G"])}
ITEMS=[("p-92c134","case","Cases",169),("p-3fa251","handle","Handles",199),("p-3a2604","pocket","Pockets",79)]


def run(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=L["I"]["SHOP"]["load"](str(path))
    visit=L["I"]["exercise"]
    visit.__globals__.update(CASES=CASES,PRICE=ITEMS)
    rows={}
    for rule,n,filled,route in product(CASES,(1,3),(0,1),("direct","finish")):
        row=visit(pair,rule,n,filled,route,int(route=="finish" and not filled))
        rows[f"{rule}/{n}/{filled}/{route}"]=row
    return arm,json.loads(json.dumps(rows))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(run,[(root,s) for s in sys.argv[2:]]):
            if arm=="u65":base=rows
            r=R["compare"](rows,base)
            if arm=="u65":r["changes"]=base
            out[arm]=r
            print(arm,r["by"]["total"],{k:len(v) for k,v in r["flags"].items()},file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
