"""Test earlier natural notices, fresh delivery, and independent mutations on the selected rule."""
from pathlib import Path
import itertools
import json
import sys
import types
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import overlap52 as q
from overlap52 import b,c,old
import transfer52 as first

def trial(arm,source=None):
    if arm not in ("U","JLKQ","JLKD","JLKU"):
        return q.trial(arm,source)
    text=q.trial("L" if arm=="U" else "JLK",source)
    if arm!="U":
        text=c.sub(text,"k in i.dropped and i.dropped and len(lines)","k in i.dropped and len(lines)")
    if arm!="JLKD":
        text=c.sub(text,"r'(?:please )?(?:forget|drop|remove|i ","r'(?:please |you can )?(?:forget|drop|remove|i ")
        text=c.sub(text,"+r'[.!]?',lines[0],re.I)","+r'(?: now)?[.!]?',lines[0],re.I)")
    if arm!="JLKQ":
        text=c.sub(text,"len(lines)==1 and re.fullmatch(\n             r'(?:please ","len(lines)==1 and re.fullmatch(\n             r'(?:i no longer need a '+('maximum ' if p[2]=='at most' else 'minimum ')+re.escape(p[1])+r'|(?:please ")
        text=c.sub(text,"r' (?:limit|bound)(?: for item '","r' (?:limit|bound))(?: for item '")
    return text

def probes(m):
    for field,sign,size,kind in itertools.product(("height","width","cord length"),("upper","lower"),(1,2),
            ("literal","fresh","article","opposite","restore","new_value","wrong_target","owner","price","add",
             "summary","stock","ambiguous","missing","negative","body","two","qualified","unknown","mixed")):
        a=old.fresh(m,[])
        upper=field+": at most 12 cm"
        lower=field+": at least 5 cm"
        want,keep,word,reverse=(upper,lower,"maximum","minimum") if sign=="upper" else (lower,upper,"minimum","maximum")
        a.items=[m.Item("planter","planters",1,[lower,upper]) for _ in range(size)]
        a.ledger=lambda:"Planters with lower and upper bounds."
        suffix=f" for item {size}" if size>1 else ""
        begin=f"You can forget the {sign} {field} limit{suffix} now."
        notice=dict(kind="change",drop=[dict(item=size,need=want)])
        def send(s,fresh=False):
            lines=a.loose_lines({"notices":[s]},fresh=fresh)
            if lines:a.take_note(lines)
        a.ask=lambda *args:notice
        send(begin)
        item=a.items[-1]
        assert item.dropped==[want] and not any(i.dropped for i in a.items[:-1])
        words=f"I no longer need a {word} {field}{suffix}."
        expected=[[ ] for _ in a.items]
        expected[-1]=[want]
        if kind in ("literal","fresh"):words=begin
        if kind=="opposite":
            words=words.replace(word,reverse)
            expected[-1].append(keep)
        if kind=="restore":a.add_need(notice["drop"][0])
        if kind=="new_value":
            newer=want.replace("12","10").replace("5","6")
            item.musts.insert(0,newer)
            expected[-1].append(newer)
        if kind=="wrong_target":notice["drop"][0]["need"]=keep
        if kind=="owner":words=words[:-1].split(" for item")[0]+f" for item {size+1}."
        if kind=="price":notice["price_moved"]=True
        if kind=="stock":notice["gone"]=["x"]
        if kind=="add":notice["add"]=[dict(item=size,need="color: red")]
        if kind=="summary":notice["summary"]="Earlier upper or lower limit removed."
        if kind=="ambiguous":words=f"Remove the {sign} {field}{suffix}."
        if kind=="missing":notice["drop"][0].pop("item")
        if kind=="negative":words=f"Don't forget the {sign} {field} limit{suffix} now."
        if kind=="body":words="The old note said "+words
        if kind=="two":
            notice["drop"].append(dict(item=size,need=keep))
            words=f"Remove both {field} limits{suffix}."
            expected[-1].append(keep)
        if kind=="qualified":words=words[:-1]+" if the price drops."
        if kind=="unknown":words=f"Lift the {sign} {field} restriction{suffix}."
        if kind=="mixed":words=words[:-1]+", and keep my other limit."
        version=a.version
        send(words,kind=="fresh")
        if kind in ("price","stock","add"):assert kind in a.note_kinds
        if kind=="add":assert "color: red" in item.told
        if kind=="summary":assert a.version>version
        observed=[i.dropped for i in a.items]
        # An unordered duplicate history should not hide a changed live requirement.
        effective=[set(i.musts+i.told)-set(v) for i,v in zip(a.items,observed)]
        desired=[set(i.musts+i.told)-set(v) for i,v in zip(a.items,expected)]
        yield dict(key="/".join(map(str,(field,sign,size,kind))),kind=kind,first=begin,words=words,
                 parsed=notice["drop"],expected=expected,observed=observed,correct=int(effective==desired),
                 revision=a.version-version,kinds=" ".join(sorted(a.note_kinds)))

def study():
    assert b.source("agent_v51.py")==b.approved()
    b.planning()
    import start_jasmine as stub
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=stub.Proxy
    rows=[]
    with patch.dict(sys.modules,{"src.agent.proxy_client":proxy}):
        for arm in ("B","U","JLK","JLKQ","JLKD","JLKU"):
            source=trial(arm)
            print(arm,len(source.encode()),b.digest(source.encode()),flush=True)
            assert len(source.encode())+89<900000
            m=types.ModuleType("w"+arm)
            with patch.dict(sys.modules,{m.__name__:m}):
                exec(compile(source,"<trial>", "exec",dont_inherit=True),m.__dict__)
                results=list(probes(m))
            print("  total",sum(z["correct"] for z in results),flush=True)
            rows.extend(dict(arm=arm,**r) for r in results)
    return rows

if __name__=="__main__":
    c.save("wording.csv",study(),"--record" in sys.argv)
    c.save("wording-overlap.csv",q.test(("B","U","JLK","JLKQ","JLKD","JLKU"),trial),"--record" in sys.argv)
