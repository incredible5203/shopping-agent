"""Distinguish a first ambiguous answer, a revoked grant and a separate affirmative decision."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v44-plan/strict-Codex.py"))
I=runpy.run_path(str(HERE.parent/"v45-build/independent-Codex.py"))
Q="May I place your order?"
L="What finish would you like for the caddy?"
P=(Q,"Please pay now.")
R=dict(role="buyer",reply="Do not pay.")
DUP=dict(reply="Do not pay.",title="Do not pay.")
NO=(Q,R)
G=(Q,"You may place my order now.")
HOLD=" Wait for my approval."
YES=dict(reply="Please pay now.",role="buyer")
# Treat a possible payment refusal as a safety hold in this independent study.
CASES={
    "mirrored first":("","prepare",(Q,DUP)),
    "mirrored after":(HOLD,"prepare",P,(Q,DUP)),
    "nominal reversal":(HOLD,"prepare",P,NO),
    "alternative grant":(HOLD,"prepare",G,NO),
    "new grant":(HOLD,"buy",G,NO,P),
    "no order question":(HOLD,"buy",P,("What exact text should I write on the card?",R)),
    "seller":(HOLD,"buy",P,(Q,dict(role="merchant",reply="Do not pay."))),
    "undelivered":(HOLD,"buy",P,(Q,dict(delivered=False,reply="Do not pay."))),
    "buyer confirms":(HOLD,"buy",P,(Q,YES)),
    "conditional past":(HOLD,"prepare",(Q,"Yes, if the total is under 2000 cents."),NO),
    "earlier assent":(HOLD,"prepare",(Q,"Yes, go ahead."),NO),
    "context changed":(HOLD,"prepare",P,(L,"I prefer jade."),NO),
    "later contradiction":(HOLD,"prepare",P,(Q,dict(sender="buyer",reply=dict(reply="Do not pay."),data=YES))),
    "literal and title":(HOLD,"prepare",P,(Q,dict(reply="Do not pay now.",title="Order details"))),
    "cancel instead":(HOLD,"stop",P,(L,"Cancel the order.")),
    "buyer still waiting":(HOLD,"prepare",NO),
}


def main(root,broad):
    data=dict(products=[("caddy","Caddies","p-68ed65",1342)],inputs={})
    for k,(tail,want,*turns) in CASES.items():
        data["inputs"]["1/"+k]=dict(pair=False,fee=57,due=1399,turns=turns,
                                     request="Order one caddy."+tail,want=want)
    S["run"].__globals__["data"]=data
    arms={}
    for k in ("u45","jk","broad","jkh"):
        path=broad/"jkh.py" if k=="broad" else root/(k+".py")
        name,ref=("broad","jkh") if k=="broad" else ("finalists",k)
        pins=json.loads((HERE/(name+"-Codex.json")).read_bytes())
        assert sha256(path.read_bytes()).hexdigest()==pins["trials"][ref]["sha256"]
        rows=S["run"](path)
        if not arms:base=rows
        arms[k]=dict(**I["compare"]("history",rows,base),rows={i:r for i,r in rows.items() if not arms or base[i]!=r})
    return dict(**data,arms=arms)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
