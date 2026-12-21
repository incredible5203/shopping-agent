"""Replay complete acknowledgments through real shopper reply and catalog ingestion methods."""
from collections import Counter
import itertools
from pathlib import Path
import sys
import types
from unittest.mock import patch
import json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pin52 as b

def scenarios(m):
    p=b.planning()
    for channel,product,side,n,style in itertools.product(("shopper","catalog"),
            (("valance","drop length","cm"),("kettle","capacity","ml"),("bookshelf","depth","cm")),
            ("upper","lower"),(1,2),("repeat","replace","variant","combined","restore","opposite","budget","receipt","duplicate")):
        name,field,unit=product
        a=p.w.old.fresh(m,[])
        upper=f"{field}: at most 180 {unit}"
        lower=f"{field}: at least 75 {unit}"
        target,keep,word=(upper,lower,"maximum") if side=="upper" else (lower,upper,"minimum")
        a.items=[m.Item("jar","jars",1,[upper,lower]) for _ in range(n-1)]+[m.Item(name,name+"s",1,[upper,lower])]
        a.budget=5500
        a.ledger=lambda:"Current product constraints "+str(a.needs_now())
        a.process=[dict(when="order",step="Ask me for permission to buy",reply=True)]
        a.approval_turn=1
        a.rows={"x":{"color":"white"}}
        a.cart_lines={"x":1}
        a.order_view=lambda:({"x":1},{"x":1500},1500,"USD",[])
        payload=[]
        def ask(task,text,*args,**kwargs):
            assert task=="note" and words in text,task
            payload.append(words)
            return change
        a.ask=ask
        def send():
            if channel=="shopper":
                a.reply_pushes("message",{"answer":"Understood.","updates":[words]})
            else:
                a.observe("catalog",{"notices":[words]})
        owner=f" for item {n}" if n>1 else ""
        words=f"Please forget the {side} {field} limit{owner}."
        change={"kind":"change","drop":[{"item":n,"need":target}]}
        send()
        assert a.items[-1].dropped==[target] and len(payload)==1
        initial=a.gate_key("order")
        a.gate_ok.add(initial)
        assert not a.gate_due("order")
        if style!="duplicate":words=f"I no longer need a {word} {field}{owner}."
        required=[keep]
        if style=="variant":a.rows["x"]["color"]="green"
        if style=="replace":
            other=target.replace("180","150").replace("75","90")
            a.items[-1].musts.insert(0,other)
        if style=="opposite":
            words=f"Please remove the {'lower' if side=='upper' else 'upper'} {field} bound{owner}."
            change["drop"][0]["need"]=keep
            required=[]
        if style=="restore":a.add_need(change["drop"][0])
        if style=="budget":change.update(budget=3600)
        if style=="receipt":change.update(summary="Recorded this withdrawal again.")
        if style=="combined":
            change.update(budget=2400,add=[dict(item=n,need="color: red")])
            required.append("color: red")
        send()
        assert len(payload)==(1 if style=="duplicate" else 2)
        assert all(not x.dropped for x in a.items[:-1])
        assert a.budget==({"combined":2400,"budget":3600}.get(style,5500))
        got=[k for i,k in a.needs_now() if i==n]
        assert a.gate_due("order") or style in ("repeat","duplicate"),style
        yield dict(key="/".join(map(str,(channel,name,side,n,style))),channel=channel,case=style,delivered=payload,
             expected=required,active=got,correct=int(got==required),due=a.gate_due("order"),budget=a.budget,
             notes=len(a.notes),version=a.version,cleared=a.items[-1].dropped)

def load(path):
    b.planning()
    import start_jasmine as stub
    m=types.ModuleType("amendments")
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=stub.Proxy
    with patch.dict(sys.modules,{m.__name__:m,"src.agent.proxy_client":proxy}):
        exec(compile(path.read_bytes(),str(path),"exec",dont_inherit=True),m.__dict__)
        return list(scenarios(m))

def check(results):
    assert set(results)=={"agent_v51.py",*b.SOURCES[:2]}
    old=results["agent_v51.py"]
    current=results["agent.py"]
    assert current==results["dist/agent.py"] and len(current)==len(old)==216
    assert all(r["correct"] for r in current)
    for r,s in zip(old,current,strict=True):
        assert r["key"]==s["key"] and r["delivered"]==s["delivered"]
        assert s["due"]==(s["case"] not in ("duplicate","repeat"))
    return [len(old),sum(r["correct"] for r in old),sum(r["correct"] for r in current)]

if __name__=="__main__":
    assert b.source("agent.py")==b.source("dist/agent.py")==b.approved()
    assert b.digest((b.FORK/"agent_v51.py").read_bytes())==b.BASE
    results={name:load(b.FORK/name) for name in ("agent_v51.py",*b.SOURCES[:2])}
    print(check(results),flush=True)
    file=HERE/"delivery.json"
    if "--record" in sys.argv:file.write_text(json.dumps(results,sort_keys=True,indent=1)+"\n")
    assert results==json.loads(file.read_bytes())
