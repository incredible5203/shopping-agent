"""Locate divergences and require observed and unobserved visits to match exactly."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v39-plan"
E=runpy.run_path(str(OLD/"trace-Codex.py"))
M=runpy.run_path(str(HERE/"sequence-Codex.py"))["M"]
F=M["F"]


def path(agent,k):
    group,key=k.split("/",1)
    if group in M["groups"]:return M["do"][group](agent,M["groups"][group][key],"direct")
    return E["path"](agent,k)


def record(agent,key):
    reference=path(agent,key)
    cls=agent[0].Loom
    events=[]
    def state(ep):
        return {k:deepcopy(getattr(ep,k,None)) for k in ("step","msg_used","mandate","pay_term","term_turn",
           "reply_failed","joint_at","block_turn","cancelled_order","cart_cancelled","order_dialogue",
           "payment_context","basket_clause","held_grant","checkout_quote_pending","cart_lines","chosen")}
    def wrap(name):
        original=getattr(cls,name)
        def observe(ep,*a,**kw):
            before=state(ep)
            detail={}
            if name=="note_reply":detail.update(question=a[3],number=a[2])
            if name=="act":detail.update(operation=a[0],args=deepcopy(a[1]))
            row=dict(name=name,before=before,**detail)
            events.append(row)
            if name=="note_reply":
                def local(frame,event,result):
                    if event=="return" and frame.f_code is original.__code__:
                        row["conditions"]={k:bool(frame.f_locals[k]) for k in
                           ("direct","topic","scoped","order_turn","simple","active","limit","current","linked","request","waive","consent","command","revise")
                           if k in frame.f_locals}
                prior=sys.getprofile()
                try:
                    sys.setprofile(local)
                    result=original(ep,*a,**kw)
                finally:sys.setprofile(prior)
            else:result=original(ep,*a,**kw)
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
        keys=["independent/waive and approve","independent/held above","independent/new authorization",
              "independent/only edit","independent/after pay only","second/put one","second/reversed steps",
              "second/order and prepare","second/new stop together","kettle/held confirmed","kettle/held dear",
              "kettle/decoration","kettle/third question","kettle/third regrant","kettle/reduced limit",
              "follow/held later refusal","follow/buyer authorizes","follow/hold after yes","follow/new hold in words",
              "follow/held seller","follow/price after aside","follow/quoted authorization"]
        if p.stem in ("u39","lqev","rqev"):
            keys+=["event/uncovered","event/renewed","choice/outside","choice/other speaker",
                   "choice/renew after veto","question/outside","question/pay","question/failed"]
        result[p.stem]={key:record(agent,key) for key in keys}
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
