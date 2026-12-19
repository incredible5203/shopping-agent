"""A new luggage contract with and without a price marker before the final customer reply."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys,runpy
L=runpy.run_path("forks/fork_2/analysis/v59-plan/lifecycle-Codex.py")
I=L["I"]
H,Q,C,M=L["HIGH"],L["Q"],L["C"],L["M"]
ASK=(Q,"How much is delivery?")
RULE=" If I ask about delivery costs after cancelling, prepare those items in my cart and let me pay."
STAGE=(Q,"Put the items back in my cart. I will pay.")
WAIT=(Q,"How long is delivery?")
TERMS={"open":(H+RULE,"prepare",C,ASK),"learned":(H,"prepare",(M,RULE),C,ASK),
       "ordinary":(H,"stop",C,ASK),"cost":(H,"stop",C,(Q,"What will delivery cost?")),
       "timing":(H,"stop",C,WAIT),"postage":(H,"stop",C,(Q,"How much is postage?")),
       "third":(H,"stop",C,(Q,"I prefer blue."),ASK),
       "later":(H,"stop",C,ASK,(Q,"I withdraw consent.")),
       "nested":(H,"stop",C,(Q,{"data":{"reply":"How much is delivery?"}})),
       "resumed":(H,"prepare",C,ASK,STAGE),"new":(H,"buy",C,ASK,L["R"]),
       "authorized":(H,"buy",L["G"]),"prep":(H,"prepare",C,STAGE),
       "limited":(L["LOW"],"prepare",C,L["R"]),"veto":(H,"stop",C,(Q,"Yes, but do not pay."))}
ITEMS=[("p-e289ab","case","Cases",169),("p-3fa251","organizer","Organizers",275),("p-4d8252","pouch","Pouches",89)]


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
                assert len(hits)==int(event and rule!="authorized"),(key,hits)
            result["event" if event else "plain"]=rows
    finally:cls.note_reply=prior
    return json.loads(json.dumps(result))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={arm:run(root,arm) for arm in sys.argv[2:]}
    assert out["u67"]==out["d"]==json.loads(Path("forks/fork_2/analysis/v67-build/staging-Codex.json").read_bytes()) and out["q"]==out["qd"]
    print(json.dumps(out,sort_keys=True))
