"""Isolate order signatures and approval expiry without dispatching a purchase."""
from pathlib import Path
import itertools
import sys
import types
from unittest.mock import patch
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import final52 as final
from final52 import b,c,w

def probes(m):
    for size,sign,prior,kind in itertools.product((1,2),("upper","lower"),(False,True),
        ("same","currency","price","amount","stock","new_budget","edit","other","readd","quantity","summary",
         "change","expiry","add","duty","different_id","new_total","row","new_fact","cancelled")):
        o=w.old.fresh(m,[])
        upper="width: at most 18 cm"
        lower="width: at least 11 cm"
        target,keep,word=(upper,lower,"maximum") if sign=="upper" else (lower,upper,"minimum")
        o.items=[m.Item("case","cases",1,[upper,lower]) for _ in range(size)]
        o.items[-1].dropped=[target]
        o.budget=5000
        o.process=[dict(when="order",step="Ask for permission to buy",reply=True)]
        bag={str(n):1 for n in range(size)}
        prices={k:500 for k in bag}
        o.cart_lines=bag.copy()
        o.rows={k:{"color":"blue"} for k in bag}
        o.approval_turn=2
        o.ledger=lambda:"Current product facts."
        view=[bag,prices,sum(prices.values()),"USD",[]]
        o.order_view=lambda:tuple(view)
        old=o.gate_key("order")
        if prior:o.gate_ok.add(old)
        assert o.gate_due("order")!=prior and o.approval_due()
        note=dict(kind="change",drop=[dict(item=size,need=target)])
        text=f"I no longer need a {word} width for item {size}."
        if kind=="currency":view[3]="GBP"
        if kind=="price":prices["0"]+=50
        if kind=="amount":bag["0"]=2
        if kind=="stock":note["gone"]=["0"]
        if kind=="new_budget":note["budget"]=400
        if kind=="edit":o.cart_at+=1
        if kind=="other":
            text=text.replace(word,"maximum" if sign=="lower" else "minimum")
            note["drop"][0]["need"]=keep
        if kind=="readd":o.add_need(note["drop"][0])
        if kind=="quantity":o.items[0].qty+=1
        if kind=="summary":note["summary"]="Already removed."
        if kind=="change":note["price_moved"]=True
        if kind=="expiry":o.approval_turn=3
        if kind=="add":note["add"]=[dict(item=size,need="color: green")]
        if kind=="duty":o.process.append(dict(when="order",step="Report the total",reply=False))
        if kind=="different_id":bag["new"]=bag.pop("0")
        if kind=="new_total":view[2]+=1
        if kind=="row":o.rows["0"]["color"]="red"
        if kind=="new_fact":o.items[0].told.append("size: large")
        if kind=="cancelled":o.invalidate_terms(old)
        o.ask=lambda *args:note
        o.take_note([text])
        due=o.gate_due("order")
        expected=not (prior and kind=="same")
        yield dict(key="/".join(map(str,(size,sign,int(prior),kind))),kind=kind,prior=int(prior),expected=int(expected),
                   due=int(due),key_changed=int(o.gate_key("order")!=old),correct=int(expected==due),
                   unauthorized=int(expected and not due),needs=o.needs_now())

def study():
    chosen=final.candidate()
    import start_jasmine as stub
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=stub.Proxy
    rows=[]
    with patch.dict(sys.modules,{"src.agent.proxy_client":proxy}):
        for arm,source in (("B",b.approved()),("JLK",w.trial("JLK")),(final.ARM,chosen)):
            m=types.ModuleType("grants"+arm)
            with patch.dict(sys.modules,{m.__name__:m}):
                exec(compile(source,"<trial>", "exec",dont_inherit=True),m.__dict__)
                results=list(probes(m))
            print(arm,Counter((r["correct"],r["unauthorized"]) for r in results))
            assert not any(r["unauthorized"] for r in results)
            rows.extend(dict(arm=arm,**r) for r in results)
    return rows

if __name__=="__main__":c.save("consent.csv",study(),"--record" in sys.argv)
