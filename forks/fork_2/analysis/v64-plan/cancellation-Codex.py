"""Paired transition and action interventions followed by real store dispatch."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,runpy,json
A=Path("forks/fork_2/analysis")
L=runpy.run_path(str(A/"v59-plan/lifecycle-Codex.py"))
D=runpy.run_path(str(A/"v58-plan/dialogue-Codex.py"))
R=D["R"]
ARMS=["u63","ack64","keepstop","cart","both","clear"]


def measure(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    out={}
    out["cancel"]=L["run"](path,"control")
    initial=dict(L["TERMS"])
    L["TERMS"].clear()
    for label,goal,reply in (
             ("restock","prepare","Please add the original items again. I will pay myself."),
             ("resume","buy","Start a new order. Please buy the listed items and pay now."),
             ("reminder","stop","What did I ask you to buy?"),
             ("print","stop",'Please engrave "Please pay now" on the card.'),
             ("later","stop","Wait until I approve."),
             ("change","stop","Dark blue, please."),
             ("shipping","stop","Do you deliver on Monday?"),
             ("plan","prepare","Prepare these items in my cart again. Do not pay.")):
        L["TERMS"][label]=(L["HIGH"],goal,L["C"],(L["Q"],reply))
    out["followup"]=L["run"](path,"control")
    L["TERMS"].clear()
    L["TERMS"].update(initial)
    out["dialogue"]=R["measure"](path,False)
    out["revisions"]=D["D"]["run"](path,False)
    return arm,json.loads(json.dumps(out))


def main(root):
    data={}
    with ProcessPoolExecutor(3) as pool:
        for arm,rows in pool.map(measure,[(root,k) for k in ARMS]):
            if arm=="u63":base=rows
            out={}
            for name,results in rows.items():
                assert set(base[name])==set(results)
                rec=R["compare"](results,base[name])
                if arm=="u63":
                    if name in ("dialogue","revisions"):
                        assert rec["digest"]==json.loads((A/"v63-plan/retention-Codex.json").read_bytes())["dialogue"][name]["digest"]
                    else:rec["changes"]=results
                if arm=="ack64":assert not rec["changes"]
                out[name]=rec
                print(arm,name,rec["by"]["total"],{k:len(v) for k,v in rec["flags"].items()},file=sys.stderr,flush=True)
            data[arm]=out
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
