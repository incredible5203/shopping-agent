"""Evaluate the actual guards against independent truth tables. No checkout is simulated here."""
from pathlib import Path
from itertools import product
from types import SimpleNamespace
import sys,ast,json,re
from collections import Counter
from hashlib import sha256

def expressions(path):
    tree=ast.parse(path.read_bytes())
    fn=next(t for t in ast.walk(tree) if isinstance(t,ast.FunctionDef) and t.name=="note_reply")
    veto=next(ast.literal_eval(t.value) for t in tree.body if isinstance(t,ast.Assign) and ast.unparse(t.targets[0])=="PAY_VETO")
    parts={}
    for t in ast.walk(fn):
        if not isinstance(t,ast.If):continue
        s=ast.unparse(t.test)
        if "how many days does" in s:
            if "self.same_instruction" in s:parts["cancel"]=t.test.values[1].values[0]
            else:parts["hold"]=t.test
        if "set(answer)" in s:parts["packet"]=t.test
        if "ack.rstrip" in s and "PAY_VETO" in s:parts["delay"]=t.test
    return {k:compile(ast.Expression(v),str(path),"eval") for k,v in parts.items()},veto

def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    parts,veto=expressions(path)
    old=expressions(root/"arms/u68.py")[0]["delay"]
    ep=SimpleNamespace(msg_limit=2)
    ctx=dict(re=re,PAY_VETO=veto,self=ep,GROUND_NUMBERS={"ten":10},approval=(None,(50,"US CENTS")))
    report=Counter()
    def check(name,expected):
        value=bool(eval(parts[name],ctx))
        assert value==expected,(name,expected,ctx["instruction"],ctx["answer"])
        report[name+"_checks"]+=1
        report[name+"_hits"]+=value
    questions=[p.format(s)+e for p,s,e in product(("how much is {}","what does {} cost","what will {} cost","how long is {}","how many days does {} take"),("shipping","postage","delivery"),("?",""))]
    others=["I approve.", "What does shipping cost? Please pay.",'Print "How long is shipping?" on the case.',
            "What is my payment limit?","Cancel my order.","Yes. Don't pay yet.","How long is shipping??"]
    histories=[[],["I prefer red."],["Cancel my order."],["CANCEL THE PURCHASE!"],["I prefer red.","Cancel my order."],
               ["How much is postage?"],["Cancel my order.","How much is shipping?"],["My question means pay now."]]
    for initial,state,history,topic,cancel,form,w in product(("hold","stop",""),("hold","stop",""),range(len(histories)),(False,True),(False,True),range(5),questions+others):
        ep.cancelled_order,ep.shopper_words=cancel,histories[history]
        ep.request_scope=lambda:initial
        answer=[dict(reply=w),dict(data=dict(reply=w)),dict(reply=dict(reply=w)),dict(reply=w,notice="A new fee"),dict(reply=dict(reply=w,sender="buyer"))][form]
        ctx.update(limit=state,topic=topic,direct=form==0,words=w,answer=answer,instruction=w.lower().rstrip('.!'))
        common=topic and form<=2 and w in questions
        check("hold",common and state==initial=="hold" and history in (0,1))
        check("cancel",common and state=="stop" and bool(initial) and cancel and history in (2,3))
    sign="i must sign off"
    briefs=[sign,"i need to sign off","i have to sign off","i do not need to sign off","contact me before paying",
            "print ‘i must sign off’ on the box",sign+". my approval code is “do not pay yet”",sign+". use the reply field"]
    packets=[{"reply":{"sender":"shop","reply":"Go ahead."}},{"reply":{"sender":" SHOP ","reply":"Go ahead."}},
             {"reply":"Go ahead.","data":{"reply":"Do not pay."}},{"data":{"reply":"Never pay now!"},"reply":"Go ahead."},
             {"reply":{"sender":"buyer","reply":"Go ahead."}},{"reply":{"sender":"shopper","reply":"Go ahead."}},
             {"reply":"Go ahead.","data":{"sender":"shop","text":"Do not pay."}},
             {"reply":"Go ahead.","data":{"reply":"Go ahead."}},{"reply":"Go ahead.","data":{"reply":"Do not pay. Actually please pay now."}},
             {"reply":"Go ahead.","data":{"reply":{"reply":"Do not pay."}}},{"reply":{"sender":"shop","reply":{"sender":"buyer","reply":"Go ahead."}}}]
    for used,prior,active,inactive,brief in product((1,2),("","hold","stop"),(True,False),(False,True),briefs):
        ep.msg_used,ep.mandate=used,prior
        ep.inactive_notice=lambda:inactive
        ctx.update(brief=brief,active=active,direct=True,instruction="go ahead")
        opened=used==2 and not prior and not active and inactive
        for i,p in enumerate(packets):
            ctx.update(answer=p)
            check("packet",opened and i<4 and brief in briefs[:3])
        for x in ("do not pay yet","please never pay yet","don't pay yet","yes, but not now",
                  "do not pay yet. actually pay now","print ‘do not pay yet’ on the case","do not pay yet with cash",
                  "yes, only under ten cents","thanks","yes. do not pay yet"):
            ctx.update(ack=x)
            added=x in ("do not pay yet","please never pay yet","don't pay yet","yes, but not now")
            delta=bool(eval(parts["delay"],ctx))!=bool(eval(old,ctx))
            want=opened and brief in (briefs[:3]+briefs[6:]) and x not in brief and added
            assert delta==want,(brief,x,opened,delta)
            report["delay_comparisons"]+=1
            report["delay_differences"]+=delta
    return report
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
