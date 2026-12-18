"""Observe the first divergent state at existing dispatch points, checking observer neutrality."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
LOAD=lambda x:runpy.run_path(str(x))
T=LOAD(HERE.parent/"v37-build/stores-Codex.py")
P=LOAD(HERE/"permissions-Codex.py")
H=P["H"]
F=T["F"]


def path(agent,k):
    if k.startswith("craft/"):
        return T["craft"](agent,T["plans"]()["10/"+k[6:]],"direct",True)
    if k.startswith("frame/"):
        return T["frame"](agent,T["shelf"]()["material/waxed cherry/"+k[6:]],"finish")
    if k.startswith("stock/"):
        return T["strainer"](agent,"stock",T["EVENTS"][k[6:]],"finish",True)
    if k=="compound":
        key="very light frosted silver ocean blue/no edit"
        return T["public"](agent,key,T["colors"]()[key])
    spec=P["fresh"]()[k[6:]] if k.startswith("fresh/") else H["cases"]()[k]
    return H["exercise"](agent,spec,"direct")


def record(agent,key):
    reference=path(agent,key)
    cls=agent[0].Loom
    events=[]
    def state(ep):
        return {k:deepcopy(getattr(ep,k,None)) for k in ("step","msg_used","mandate","pay_term","term_turn",
           "reply_failed","joint_at","block_turn","cancelled_order","cart_cancelled","order_dialogue",
           "held_grant","checkout_quote_pending","cart_lines","chosen")}
    def wrap(name):
        original=getattr(cls,name)
        def observe(ep,*a,**kw):
            before=state(ep)
            detail={}
            if name=="note_reply":detail.update(question=a[3],number=a[2])
            if name=="act":detail.update(operation=a[0],args=deepcopy(a[1]))
            row=dict(name=name,before=before,**detail)
            events.append(row)
            result=original(ep,*a,**kw)
            row["after"]=state(ep)
            if name=="note_reply":row["words"]=ep.shopper_words[-1]
            if name in ("purchase_hold","request_scope","offer_choices"):row["result"]=result
            if name=="act":row["blocked"]=[ep.edit_hold,ep.checkout_blocked]
            return result
        return observe
    names=("read_request","read_budget","request_scope","record_spending","note_reply","offer_choices",
           "act","purchase_hold","finish")
    assert all(n not in cls.__dict__ for n in names)
    try:
        for n in names:setattr(cls,n,wrap(n))
        test=path(agent,key)
        assert reference==test,(key,reference,test)
    finally:
        for n in names:delattr(cls,n)
    # Keep before and after snapshots once per distinct state.
    states={}
    def ref(row):
        h=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:16]
        assert states.setdefault(h,row)==row
        return h
    for row in events:
        row["before"]=ref(row["before"])
        row["after"]=ref(row["after"])
    return dict(observed=reference,events=events,states=states)


def run(paths):
    result={}
    for p in paths:
        agent=F["load"](str(p))
        keys=["locked/retain ceiling","locked/explicit","empty/prepare","fresh/explicit permission",
              "empty/all","ordinary/explicit edit"]
        if p.stem!="locked":
            keys+=["craft/veto without limit","craft/equivalent","stock/cancel and yes","stock/full renewal",
                   "frame/wait","frame/locked","frame/new grant","compound"]
        result[p.stem]={key:record(agent,key) for key in keys}
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
