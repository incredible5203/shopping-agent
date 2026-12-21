"""A stale reader can reuse the previous ceiling after the shopper supplied a new one."""
from pathlib import Path
import itertools
import json
import sys
import types
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bounds52 as d
from bounds52 import b,c,old

def trial(arm,source=None):
    if arm not in ("K","JK","JLK"):
        return d.trial(arm,source)
    text=d.trial("JL" if arm=="JLK" else "J",source)
    if arm=="K":
        text=c.sub(text," and k in i.dropped","")
    text=c.sub(text,"if ((p:=re.fullmatch(r'([a-z]+",
          "if (type(z.get('item')) is int and n==z['item'] and (p:=re.fullmatch(r'([a-z]+")
    tail=" and i.dropped" if arm=="K" else ""
    return c.sub(text,"',k))", """',k))"""+tail+""" and all(x.startswith(p[1]+(': at least ' if p[2]=='at most' else ': at most ')) for x in i.musts+i.told if x not in i.dropped and _words(x.split(':')[0])==p[1])""")


def overlap(m):
    for field,direction,size,mode in itertools.product(("depth","strap length","mass"),("upper","lower"),(1,2),
            ("same","revised","opposite","restore","value","synonym","unfamiliar","scope")):
        a=old.fresh(m,[])
        upper=field+": at most 18 cm"
        lower=field+": at least 11 cm"
        victim,other=(upper,lower) if direction=="upper" else (lower,upper)
        replacement=victim.replace("18","16").replace("11","12")
        mutable=mode in ("revised","value","synonym")
        # On the overlap subset place the newly supplied bound first. This exposes
        # cases where the old fallback would actually have selected the right fact.
        initial=([replacement] if mutable else [])+[upper,lower]
        a.items=[m.Item("lamp","lamps",1,list(initial)) for _ in range(size)]
        a.items[-1].dropped=[victim]
        a.ledger=lambda:"The current limits after an earlier amendment."
        expected=[[] for _ in a.items]
        expected[-1]=[victim]
        target={"item":size,"need":victim}
        owner=f" for item {size}" if size>1 else ""
        line=f"Please drop the {direction} {field} limit{owner}."
        if mode=="opposite":
            opposite="lower" if direction=="upper" else "upper"
            line=f"Please remove the {opposite} {field} bound{owner}."
            expected[-1].append(other)
        if mutable:
            expected[-1].append(replacement)
            if mode=="value":target["need"]=replacement
            if mode=="synonym":target["need"]=victim.replace("at most","maximum").replace("at least","minimum")
        if mode=="restore":
            a.add_need(target)
        if mode=="unfamiliar":
            line=f"The {field} {direction} threshold can go{owner}."
        if mode=="scope":
            line=f"Never remove the {direction} {field} limit{owner}."
        a.ask=lambda *args:{"kind":"change","drop":[target.copy()]}
        before=a.version
        a.take_note([line])
        actual=[item.dropped for item in a.items]
        yield dict(key="/".join(map(str,(field,direction,size,mode))),kind=mode,words=line,normalized=target["need"],
                   expected=expected,actual=actual,correct=int(expected==actual),revision=a.version-before)


def test(arms,make=trial):
    b.planning()
    import start_jasmine as stub
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=stub.Proxy
    result=[]
    with patch.dict(sys.modules,{"src.agent.proxy_client":proxy}):
        for arm in arms:
            text=make(arm)
            assert len(text.encode())+89<900000
            m=types.ModuleType("candidate"+arm)
            with patch.dict(sys.modules,{m.__name__:m}):
                exec(compile(text,"<trial>", "exec",dont_inherit=True),m.__dict__)
                batch=list(overlap(m))
                original=list(old.revisions(m))
                new=list(d.examples(m))
            for label,records in (("fixed",original),("new",new),("changed",batch)):
                for r in records:
                    result.append(dict(arm=arm,panel=label,key=r["key"],kind=r["kind"],correct=r["correct"],
                                       parsed=r.get("parsed",r.get("normalized")),words=r.get("second",r.get("words")),
                                       expected=r["expected"],observed=r.get("observed",r.get("actual")),revision=r.get("revision","")))
            print(arm,len(text.encode()),b.digest(text.encode()),[sum(r["correct"] for r in z) for z in (original,new,batch)],flush=True)
    return result

if __name__=="__main__":
    if "--working" not in sys.argv:
        assert b.source("agent_v51.py")==b.approved()
    c.save("overlap.csv",test(("B","JL","K","JK","JLK")),"--record" in sys.argv)
