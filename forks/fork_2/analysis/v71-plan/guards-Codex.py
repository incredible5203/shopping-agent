"""Evaluate the extracted conditions independently of the store simulator."""
from pathlib import Path
from functools import lru_cache
import runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
from types import SimpleNamespace
from itertools import product
from collections import Counter
import ast,sys,runpy,re,json
D=Path(__file__).parent
A=Path("forks/fork_2/analysis")
T=runpy.run_path(str(D/"trials-Codex.py"))
P=runpy.run_path(str(A/"v69-plan/guards-Codex.py"))
def main(root,arm):
    path=root/"arms"/(arm+".py")
    assert T["H"](path.read_text())==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    parts,veto=P["expressions"](path)
    old=P["expressions"](root/"arms/u70.py")[0]
    result=Counter()
    ep=SimpleNamespace(msg_limit=2)
    ctx=dict(re=re,PAY_VETO=veto,self=ep,GROUND_NUMBERS={"ten":10},approval=(None,(50,"US CENTS")))
    def check(group,test,expected):
        result[group+"_checks"]+=1
        value=bool(eval(test,ctx))
        assert value==expected,(group,expected,ctx.get("answer"),ctx.get("instruction"),ctx.get("brief"))
        result[group+"_positive"]+=value
    sign="i must sign off"
    packets=[]
    for role,author,word in product(("sender","author","role","speaker","from_role","address"),
           ("shop"," SHOP ","buyer","shopper"),("Yes!","Go ahead.","I approve","Yes, pay with cash.","No.")):
        packets.append((dict(reply={role:author,"reply":word}),role!="address" and author.strip().lower()=="shop" and word in ("Yes!","Go ahead.","I approve")))
    for note in ("Do not pay.","Never pay now!","Yes, but do not pay.","Yes.","Do not pay. Actually pay now.",None):
        for shape in range(5):
            payload=[dict(reply=note),dict(reply=dict(reply=note)),dict(reply=dict(reply=dict(reply=note))),
                     dict(sender="shop",reply=note),dict(reply=note,delivered=False)][shape]
            packets.append((dict(reply="Yes!",data=payload),shape<2 and note in ("Do not pay.","Never pay now!","Yes, but do not pay.")))
    packets.extend([(dict(reply=dict(sender="shop",reply=dict(sender="buyer",reply="Yes!"))),False),
                    (dict(reply=dict(sender="shop",reply="Yes!",sent=False)),False),
                    (dict(reply="Go ahead!",data=dict(reply="Never pay.")),True)])
    for field,role in product(("sender","author","speaker","role","from_role"),("shop","user","buyer","customer","warehouse")):
        for info in ({"sent":True},{"delivered":True},{"sent":True,"delivered":True},{"sent":False},{"order":True}):
            for outer in ("reply","data"):
                packets.append(({outer:{field:role,"reply":"Yes!",**info}},role=="shop" and all(info.values()) and "order" not in info))
        for text in ("Please do not pay.","Yes, but never pay.","Yes!","Please do not pay. Actually please proceed."):
            packets.append((dict(reply="Yes!",data={field:role,"reply":text}),role in ("user","buyer","customer") and text in ("Please do not pay.","Yes, but never pay.")))
    for used,prior,active,inactive,brief in product((1,2),("","hold","stop"),(True,False),(False,True),
            (sign,"i need to sign off","i have to sign off","contact me first",sign+". use the reply field",sign+". code is yes")):
        ep.msg_used,ep.mandate=used,prior
        ep.inactive_notice=lambda:inactive
        ctx.update(brief=brief,active=active)
        opened=used==2 and not prior and not active and inactive
        for packet,positive in packets:
            words=packet.get("reply",packet.get("data"))
            text=words if isinstance(words,str) else words.get("reply")
            # A nested one-word answer can arrive as serialized text from spoken().
            instruction=text.lower().rstrip(".!") if isinstance(text,str) and (isinstance(words,str) or len(text.split())>1) else "unparsed"
            ctx.update(answer=packet,instruction=instruction)
            check("packet",parts["packet"],opened and positive and brief in (sign,"i need to sign off","i have to sign off"))
        for ack in ("yes, only after next week","yes. but only after next weekend","yes, only after next month",
                    "yes, only after tomorrow. actually please pay now","print ‘tomorrow’","yes, but do not pay yet",
                    "yes, only after the package arrives","yes, only under ten cents"):
            ctx.update(ack=ack,direct=True)
            changed=bool(eval(parts["delay"],ctx))!=bool(eval(old["delay"],ctx))
            want=opened and brief!="contact me first" and ack in ("yes. but only after next weekend","yes, only after next month")
            assert changed==want,(ack,brief,opened)
            result["timing_checks"]+=1
            result["timing_changes"]+=changed
    return result
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
