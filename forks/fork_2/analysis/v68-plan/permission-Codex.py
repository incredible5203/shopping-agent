"""Separate a pending sign-off from a cancelled order and a prior agreement."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
P=runpy.run_path(str(Path(__file__).with_name("postage-Codex.py")))
I,H,Q,C,M,ASK=[P[k] for k in ("I","H","Q","C","M","ASK")]
G=P["L"]["G"]
RULE=" If I ask what postage costs, that is my consent for you to pay for these items."
TERMS={"hold":(H,"prepare",ASK),"stop":(H,"stop",C,ASK),"consent":(H,"buy",G),
       "renewed":(H,"buy",ASK,G),"cap":(P["L"]["LOW"],"prepare",ASK,G),
       "no":(H,"prepare",ASK,(Q,"Do not pay.")),
       "restart":(H,"buy",C,ASK,P["L"]["R"]),"explicit":(H,"prepare",C,ASK,P["STAGE"]),
       "open":(H+RULE,"buy",ASK),"learned":(H,"buy",(M,RULE),ASK),
       "text":(H,"prepare",(M,ASK[1])),"known":(H,"prepare",(M,"Blue."),ASK),
       "nested":(H,"prepare",(Q,{"data":{"reply":ASK[1]}})),
       "waived":(P["L"]["LOW"],"buy",ASK,(Q,"I waive my checkout limit. Please pay now.")),
       "partial":(P["L"]["LOW"],"prepare",ASK),
       "signal":(H+P["RULE"],"prepare",C,ASK)}


def run(root,arm,mode):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["SHOP"]["load"](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exercise=I["exercise"]
    exercise.__globals__.update(CASES=TERMS,PRICE=P["ITEMS"])
    def enter(ep,*args,**kw):
        previous=ep.mandate
        term=getattr(ep,"pay_term",None)
        v=prior(ep,*args,**kw)
        # Controlled state intervention after the real transition, for diagnosis only.
        if mode in ("restore","both") and previous=="hold" and not ep.mandate and ep.shopper_words[-1]==ASK[1]:
            ep.mandate=previous
        if mode in ("term","both") and term and ep.pay_term is None and ep.shopper_words[-1]==ASK[1]:
            ep.pay_term=term
        return v
    result={}
    cls.note_reply=enter
    try:
        for rule,n,filled,route in product(TERMS,(1,3),(0,1),("direct","finish")):
            key=f"{rule}/{n}/{filled}/{route}"
            result[key]=exercise(pair,rule,n,filled,route,int(not filled and route=="finish"))
    finally:cls.note_reply=prior
    return json.loads(json.dumps(result))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={arm:run(root,arm,"normal") for arm in ("u67","qd")}
    for mode in ("restore","term","both"):out[mode]=run(root,"qd",mode)
    print(json.dumps(out,sort_keys=True))
