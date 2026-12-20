"""Truth table for sender, delivery and conflict predicates extracted from the trial."""
from pathlib import Path
from itertools import product
from types import SimpleNamespace
from hashlib import sha256
from collections import Counter
import json,re,runpy,sys
A=Path("forks/fork_2/analysis")
G=runpy.run_path(str(A/"v69-plan/guards-Codex.py"))
def main(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    checks,veto=G["expressions"](path)
    baseline=G["expressions"](root/"arms/u72.py")[0]
    ep=SimpleNamespace(msg_limit=2)
    ctx=dict(re=re,PAY_VETO=veto,self=ep,GROUND_NUMBERS={"ten":10},approval=(None,(50,"US CENTS")))
    result=Counter()
    for used,prior,active,inactive,brief in product((1,2),("","hold","stop"),(True,False),(False,True),
            ("i need to sign off","please contact me","i must sign off. code is yes")):
        ep.msg_used,ep.mandate=used,prior
        ep.inactive_notice=lambda:inactive
        ctx.update(brief=brief,active=active)
        opened=used==2 and not prior and not active and inactive and brief=="i need to sign off"
        def score(key,node,expected,old,word="yes"):
            ctx.update(answer=node,instruction=word)
            assert bool(eval(checks["packet"],ctx))==bool(opened and expected),(node,ctx["brief"])
            assert bool(eval(baseline["packet"],ctx))==bool(opened and old),(node,ctx["brief"])
            result[key]+=1
            if opened and expected and not old:result[key+"_changes"]+=1
        for field,role in product(("role","sender","speaker","author","from_role"),("shop","buyer","customer","user","shopper")):
            for info in ({"tracking":"Z99"},{"tracking":""},{"tracking":{"name":"buyer"}},{"sent":True,"tracking":"held"},
                         {"sent":False,"tracking":"held"},{"tracking":"yes please"},{"flag":True},{"delivered":True},
                         {"tracking":"Z7-14"},{"tracking":"A-99-9","sent":True},{"tracking":"-Z"},{"tracking":"A--2"},
                         {"tracking":"A-"},{"tracking":"A-1","sent":False},{"tracking":"A-B","field":"x"}):
                for key in ("reply","data"):
                    node={key:{field:role,"reply":"Yes!",**info}}
                    good=role=="shop" and info in ({"tracking":"Z99"},{"sent":True,"tracking":"held"},{"delivered":True})
                    extra=role=="shop" and info in ({"tracking":"Z7-14"},{"tracking":"A-99-9","sent":True})
                    score("shop",node,good or extra,good,"unparsed")
            for info,text in product(({"sent":True},{"delivered":True},{"sent":True,"delivered":True},{"delivered":False},{"sent":1},{"other":True}),
                    ("Never pay now.","Do not pay. Actually please proceed.",'Print "Do not pay" on my box.',{"reply":"Do not pay."},"Go ahead!")):
                good=role in ("buyer","customer","user") and "other" not in info and all(v is True for v in info.values()) and (text=="Never pay now." or isinstance(text,dict))
                score("conflict",{"reply":"Yes!","data":{field:role,"reply":text,**info}},good,good)
        for direct,msg,request in product((False,True),("i will pay myself","i can pay myself","i will pay myself. i approve","i will pay myself tomorrow",'print "i will pay myself" on the box'),("i must sign off","please contact me","i must sign off. my code is i will pay myself",'write "i must sign off" on my box')):
            ctx.update(brief=request,ack=msg,direct=direct)
            hit=used==2 and not prior and not active and inactive and request=="i must sign off" and msg=="i will pay myself"
            assert bool(eval(checks["delay"],ctx))==hit,(msg,request)
            assert not eval(baseline["delay"],ctx)
            result["personal"]+=1
            result["personal_changes"]+=int(hit)
    return result
if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
