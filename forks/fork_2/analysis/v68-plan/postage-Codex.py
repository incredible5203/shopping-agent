"""A shelving contract with and without a price marker before the final customer reply."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys,runpy
L=runpy.run_path("forks/fork_2/analysis/v59-plan/lifecycle-Codex.py")
I=L["I"]
H,Q,C,M=L["HIGH"],L["Q"],L["C"],L["M"]
M="What material would you like for the shelf?"
C=(M,C[1])
ASK=(Q,"What does postage cost?")
TIME=(Q,"How long is shipping?")
STAGE=(Q,"Add them to my basket again. I will pay.")
RULE=" Asking what postage costs after cancellation means you should put the items in my cart and wait."
TERMS={"open":(H+RULE,"prepare",C,ASK),"learned":(H,"prepare",(M,RULE),C,ASK),
       "late":(H,"prepare",C,(Q,RULE),ASK),"ordinary":(H,"stop",C,ASK),
       "timing":(H,"stop",C,TIME),"long":(H,"stop",C,(Q,"How long is postage?")),
       "different":(H,"stop",C,(Q,"What does shipping cost?")),
       "case":(H,"stop",(M,"CANCEL THE PURCHASE!"),(Q,"WHAT  DOES  POSTAGE COST?")),
       "short":(H,"stop",C,(Q,"What does postage cost")),
       "preference":(H,"stop",C,(M,"What does postage cost?")),
       "more":(H,"stop",C,(Q,"How many days does shipping take?")),
       "earlier":(H,"stop",(M,"I prefer blue."),C,ASK),
       "declined":(H,"stop",C,ASK,(Q,"I revoke my approval.")),
       "nested":(H,"stop",C,(Q,{"data":{"reply":ASK[1]}})),
       "delivered":(H,"stop",C,(Q,{"reply":ASK[1],"delivered":True})),
       "resumed":(H,"prepare",C,ASK,STAGE),"new":(H,"buy",C,ASK,L["R"]),
       "authorized":(H,"buy",L["G"]),"prep":(H,"prepare",C,STAGE),
       "limited":(L["LOW"],"prepare",C,L["R"]),"veto":(H,"stop",C,(Q,"Yes, but do not pay yet.")),
       "combined":(H,"prepare",C,(Q,"What does postage cost? Add them again. I will pay.")),
       "hold":(H,"prepare",ASK)}
ITEMS=[("p-a0c432","shelf","Shelves",245),("p-e54762","bracket","Brackets",123),("p-e22315","bolt","Bolts",56)]


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["SHOP"]["load"](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exercise=I["exercise"]
    exercise.__globals__.update(CASES=TERMS,PRICE=ITEMS)
    def enter(ep,*args,**kw):
        if event and ep.cancelled_order and ep.mandate=="stop" and not hits:
            assert not ep.order_events
            ep.order_events["price",1]=ep.step
            hits.append(ep.step)
        return prior(ep,*args,**kw)
    result={}
    cls.note_reply=enter
    try:
        for event in (False,True):
            rows={}
            for rule,n,filled,route in product(TERMS,(1,3),(0,1),("direct","finish")):
                hits=[]
                key=f"{rule}/{n}/{filled}/{route}"
                rows[key]=exercise(pair,rule,n,filled,route,int(not filled and route=="finish"))
                assert len(hits)==int(event and rows[key]["states"][1][2]=="stop" or event and rule in ("learned","earlier")),(key,hits,rows[key]["states"])
            result["event" if event else "plain"]=rows
    finally:cls.note_reply=prior
    return json.loads(json.dumps(result))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={arm:run(root,arm) for arm in "u67 layout d q qd cost timing wide stay".split()}
    assert out["u67"]==out["d"]==out["layout"] and out["q"]==out["qd"]
    print(json.dumps(out,sort_keys=True))
