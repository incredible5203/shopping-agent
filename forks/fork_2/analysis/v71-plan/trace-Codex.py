"""Observe executed writes and their source locations during the actual message handler."""
from pathlib import Path
from functools import lru_cache
import runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
import sys,json
from hashlib import sha256
A=Path("forks/fork_2/analysis")
O=runpy.run_path(str(A/"v70-build/orders-Codex.py"))
F=runpy.run_path(str(A/"v70-plan/rights-Codex.py"))
P=runpy.run_path(str(A/"v70-build/optics-Codex.py"))
L=F["I"]["SHOP"]["load"]
FIELDS="mandate pay_term term_turn cancelled_order held_call checkout_permission checkout_terms reply_failed".split()
def instrument(pair):
    c=pair[0].Loom
    old=c.note_reply
    contacts=[]
    def wrapper(ep,*args,**kw):
        previous=None
        log=[]
        def local(frame,evt,arg):
            nonlocal previous
            if evt not in ("line","return"):return local
            state={k:getattr(ep,k,None) for k in FIELDS}
            if not log or log[-1]["state"]!=state:
                log.append(dict(after=previous,state=state))
            previous=frame.f_lineno
            return local
        def enter(frame,evt,arg):
            if frame.f_code==old.__code__:return local
        saved=sys.gettrace()
        try:
            sys.settrace(enter)
            value=old(ep,*args,**kw)
        finally:sys.settrace(saved)
        contacts.append(dict(events=log,answer=value,question=args[-1],words=ep.shopper_words[-1]))
        return value
    c.note_reply=wrapper
    return contacts,old
def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=L(str(path))
    events,watch=instrument(pair)
    cls=pair[0].Loom
    capture=cls.note_reply
    exe=F["I"]["exercise"]
    exe.__globals__.update(CASES=O["TERMS"],PRICE=O["ITEMS"])
    out={}
    for mode in ("normal","early"):
        for name in "long double later pref again no alone lift over buy low bound new newlow prep equal choice".split():
            def trigger(ep,*args,**kw):
                if mode=="early" and not ep.msg_used:ep.order_events["price",1]=ep.step
                return capture(ep,*args,**kw)
            events.clear()
            cls.note_reply=trigger
            row=exe(pair,name,1,0,"direct",0)
            out["drum/"+mode+"/"+name+"/1/0/direct"]=dict(contacts=events.copy(),row=row)
    play=P["play"]()
    for word in "badtag goodtag denied separate wrapper relaytwo next later tagged real inner merchant buyer change withdraw".split():
        key="failed-"+("data" if word in ("next","later","change","withdraw") else "extra")+"-"+word
        events.clear()
        cls.note_reply=capture
        row=play(pair,1,26,"sign",key)
        out["optics/1/26/sign/"+key]=dict(contacts=events.copy(),row=row)
    cls.note_reply=watch
    return out
if __name__=="__main__":
    print(json.dumps({arm:run(Path(sys.argv[1]),arm) for arm in ("u70",sys.argv[2])},sort_keys=True))
