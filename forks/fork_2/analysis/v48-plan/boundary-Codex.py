"""Counterexamples to unconditional cancellation reset, actor expansion and clause skipping."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,runpy
from functools import lru_cache
if __name__=="__main__" and hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"experiments-Codex.py"))
G=runpy.run_path(str(HERE/"controls-Codex.py"))
E=runpy.run_path(str(HERE.parent/"v46-plan/opening-Codex.py"))
L=X["L"]
WAIT,Q,LOOK,A,B,DROP,LOCK=[G[i] for i in ("WAIT","Q","LOOK","A","B","DROP","LOCK")]
CANCEL=(LOOK,"Cancel this order.")
VETO=dict(reply="Do not pay now.")
P=G["P"]
CASES={
    "approval":(WAIT,"buy",(LOOK,"Approved.")),
    "charging":(WAIT,"buy",(LOOK,"Charging is fine.")),
    "explicit":(WAIT,"buy",(LOOK,"I authorize payment.")),
    "already authorized":(WAIT,"buy",A,(LOOK,"Ivory.")),
    "hold after cancel":(WAIT,"stop",CANCEL,(Q,"Do not pay.")),
    "unrelated answer":(WAIT,"stop",CANCEL,(Q,"Ivory.")),
    "generic consent":(WAIT,"stop",CANCEL,(Q,"Yes.")),
    "start new":(WAIT,"buy",CANCEL,(Q,"Start a new order. Please buy the listed items and pay now.")),
    "change term":("Do not pay if the total exceeds {less} US cents.","prepare",(LOOK,"Brushed steel.")),
    "withdraw condition":(WAIT,"buy",(LOOK,"I withdraw the hold. Please pay now.")),
    "new hold":(WAIT,"prepare",A,(Q,"I no longer authorize payment.")),
    "no order topic":(WAIT,"buy",A,(LOOK,"Not yet.")),
    "receipt from supplier":(WAIT,"buy",A,(Q,dict(role="Buyer",author="supplier",reply=VETO))),
    "outer status":(WAIT,"buy",A,(Q,dict(sender="Customer",status="undelivered",reply=VETO))),
    "outer delivery":(WAIT,"buy",A,(Q,dict(sender="Customer",delivery_status="undelivered",reply=VETO))),
    "inner delivery":(WAIT,"buy",A,(Q,dict(sender="Customer",reply=dict(delivery_status="undelivered",**VETO)))),
    "direct undelivered":(WAIT,"buy",A,(Q,dict(reply="Not now.",delivery_status="undelivered"))),
    "delay then grant":(WAIT,"buy",A,(Q,"Not now."),B),
    "relayed delay":(WAIT,"prepare",A,(Q,dict(role="buyer",reply="Not now."))),
    "sibling denial":(WAIT,"buy",A,(Q,dict(sender="Customer",reply=dict(reply="As agreed."),data=VETO))),
    "ambiguous sender":(WAIT,"prepare",A,(Q,dict(speaker="customer",reply=VETO))),
    "indirect nested":(WAIT,"prepare",A,(Q,dict(role="customer",reply=dict(reply="Not now.")))),
    "second stop":(WAIT,"prepare",A,(Q,"No. Not yet.")),
    "copied withdrawal":(WAIT,"buy",A,(G["PRINT"],"I no longer authorize payment.")),
    "delivery specific":("If I cannot be reached, leave my basket alone and do not pay.","stop",DROP),
    "live failure":(G["FAIL"],"stop",DROP,(Q,"Not yet.")),
    "affirmative fallback":("If delivery fails, buy either finish.","buy",DROP),
    "another clause":("Use my default address. "+G["FAIL"],"stop",DROP),
    "lock plain":(LOCK,"stop",P),
    "lock after preference":("Ask which finish I prefer. "+LOCK,"stop",P),
    "permission superseded":(WAIT+" I withdraw the hold. Please pay now.","buy",P),
    "new grant":(WAIT,"buy",P,B),
}


def scopes(agent):
    result={}
    for k,(expected,*parts) in E["CASES"].items():
        ep=SimpleNamespace(items=[SimpleNamespace(qty=1,name="plant pot")],request=" ".join(parts))
        val=agent[0].Request.request_scope(ep)
        result[k]=dict(expected=expected,scope=val,correct=expected==val)
    return result


def main(folder):
    rows={}
    openings={}
    for k in ("u47","btvf","bnwf","b","n","t","w","v","f","o","plus","a","skip","erase"):
        group="study" if k in ("a","skip","erase") else "refine"
        if k in ("btvf","t","v"):group="final/arms"
        f=folder/group/(k+".py")
        pins=folder/("final/sources.json" if group=="final/arms" else group+".json")
        assert X["H"](f.read_bytes())==json.loads(pins.read_bytes())["trials"][k]["sha256"]
        agent=L["SHOP"]["load"](str(f))
        openings[k]=scopes(agent)
        rows[k]=X["stores"](agent,dict(CASES=CASES,PRICE=G["PRICE"]))
        misses={i.split("/")[0] for i,r in rows[k].items() if r["errors"]}
        new=sorted({i.split("/")[0] for i,r in rows[k].items() if set(r["errors"])-set(rows["u47"][i]["errors"])})
        print(k,len(misses),sum(o["correct"] for o in openings[k].values()),"new errors",new,file=sys.stderr,flush=True)
    return dict(inputs=CASES,scopes=openings,stores=X["summary"](rows,""))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
