"""One-variable intervention on prior event state before a post-cancellation question."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys,runpy
L=runpy.run_path("forks/fork_2/analysis/v59-plan/lifecycle-Codex.py")
I=L["I"]
H,Q,C,M=L["HIGH"],L["Q"],L["C"],L["M"]
ASK=(Q,"How much is shipping?")
RULE=" After cancellation, asking how much shipping is authorizes staging those items for me without payment."
TERMS={"open":(H+RULE,"prepare",C,ASK),"learned":(H,"prepare",(M,RULE),C,ASK),
       "ordinary":(H,"stop",C,ASK),"other":(H,"stop",C,(Q,"What will shipping cost?"))}
ITEMS=[("p-92c134","case","Cases",169),("p-3fa251","handle","Handles",199),("p-3a2604","pocket","Pockets",79)]


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["SHOP"]["load"](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exercise=I["exercise"]
    exercise.__globals__.update(CASES=TERMS,PRICE=ITEMS)
    def enter(ep,*args,**kw):
        if event and ep.cancelled_order and ep.mandate=="stop":
            assert not ep.order_events
            ep.order_events["price",1]=ep.step
            hits.append(ep.step)
        return prior(ep,*args,**kw)
    result={}
    cls.note_reply=enter
    try:
        for event in (False,True):
            rows={}
            for rule,n,route in product(TERMS,(1,3),("direct","finish")):
                hits=[]
                key=f"{rule}/{n}/0/{route}"
                rows[key]=exercise(pair,rule,n,0,route,int(route=="finish"))
                assert len(hits)==int(event)
            result["event" if event else "plain"]=rows
    finally:cls.note_reply=prior
    return json.loads(json.dumps(result))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    refs=json.loads((root/"rights.json").read_bytes())
    out={}
    for arm in ("u67","wide","d","q","qd"):
        out[arm]=run(root,arm)
        target=refs["u67"]["shipping"]["changes"]|refs[arm]["shipping"]["changes"]
        assert all(row==target[k] for k,row in out[arm]["plain"].items())
        for mode,rows in out[arm].items():
            print(arm,mode,[k for k,v in rows.items() if v["errors"]],file=sys.stderr)
    assert out["u67"]==out["d"]
    print(json.dumps(out,sort_keys=True))
