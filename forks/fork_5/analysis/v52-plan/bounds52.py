"""Test withdrawal direction, ownership and revision separately from shopping outcomes."""
from pathlib import Path
import itertools
import json
import sys
import types
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cart52 as c
from cart52 import b
sys.path.insert(0,str(b.Q))
import branches51 as old

# J compares a normalized dropped target. L requires support from the current words.
# Together they suppress the single repeated withdrawal before recording any change.
def trial(arm,source=None):
    text=b.approved() if source is None else source
    if arm=="B":
        return text
    assert arm in ("J","L","JL","L0")
    tag="        changed+=[self.drop_need(entry,lines) for entry in wanted['drop']]"
    begin="""        if len(wanted['drop'])==1:
            z=wanted['drop'][0]
            n=self.entry_item(z)
            i=self.items[n-1]
            k=str(z['need']).strip().replace(': maximum ',': at most ').replace(': minimum ',': at least ')
"""
    a=""" and k in i.dropped"""
    e=("" if arm=="L0" else " and i.dropped")+""" and len(lines)==1 and re.fullmatch(
             r'(?:please )?(?:forget|drop|remove|i (?:no longer|do not) need) (?:my |the )?'+
             ('(?:upper|maximum)' if p[2]=='at most' else '(?:lower|minimum)')+' '+re.escape(p[1])+
             r' (?:limit|bound)(?: for item '+str(n)+(')' if len(self.items)>1 else ')?')+r'[.!]?',lines[0],re.I)"""
    check="""            if ((p:=re.fullmatch(r'([a-z]+(?: [a-z]+)?): (at most|at least) [0-9]+(?:[.][0-9]+)?(?: [a-z]+)?',k))"""+(a if "J" in arm else "")+(e if "L" in arm else "")+"""):
                wanted['drop']=[]
"""
    return c.sub(text,tag,begin+check+tag)


def examples(m):
    # Independently vary both bounds, presence of a second owner and a competing amendment.
    examples=("equivalent","formal","wrong_owner","other","stale","new_budget","restored","synonym",
              "stated_again","unfamiliar","other_property","other_item","same_side_new_value","new_price")
    for field,direction,size,case in itertools.product(("depth","strap length","mass"),("upper","lower"),(1,2),examples):
        a=old.fresh(m,[])
        upper=field+": at most 18 cm"
        lower=field+": at least 11 cm"
        original,opposite=(upper,lower) if direction=="upper" else (lower,upper)
        other="lower" if direction=="upper" else "upper"
        synonym="maximum" if direction=="upper" else "minimum"
        a.items=[m.Item("pouch","pouches",1,[upper,lower,"weight: at most 200 g"]) for _ in range(size)]
        owner=size
        item=a.items[owner-1]
        item.dropped=[original]
        a.ledger=lambda:"Unrelated inventory and two independent limits."
        who=f" for item {owner}" if size>1 else ""
        target={"item":owner,"need":original}
        line=f"Please remove my {direction} {field} limit{who}."
        want=[[original] if i==owner else [] for i in range(1,size+1)]
        got={"kind":"change","drop":[target]}
        if case=="formal":
            line=f"I do not need the {synonym} {field} bound{who}!"
        if case=="wrong_owner":
            line=f"Please remove my {direction} {field} limit for item {size+1}."
        if case in ("other","stale"):
            line=f"Drop the {other} {field} limit{who}."
            want[-1].append(opposite)
            if case=="other":target["need"]=opposite
        if case=="new_budget":got["budget"]=950
        if case=="new_price":got["price_moved"]=True
        if case=="restored":
            a.add_need(target)
            assert not item.dropped
        if case=="synonym":target["need"]=original.replace("at most","maximum").replace("at least","minimum")
        if case=="stated_again":line=f"Forget the {direction} {field} limit for item {owner}."
        if case=="unfamiliar":line=f"The {field} {direction} threshold can go{who}."
        if case=="other_property":
            target["need"]="weight: at most 200 g"
            line=f"Drop the upper weight limit{who}."
            want[-1].append(target["need"])
        if case=="other_item":
            if size==1:continue
            target["item"]=1
            line=f"Drop the {direction} {field} limit for item 1."
            want[0].append(original)
        if case=="same_side_new_value":
            changed=original.replace("18","16").replace("11","12")
            item.told=[changed]
            line=f"Drop the {direction} {field} limit{who}."
            target["need"]=changed
            want[-1].append(changed)
        prior=a.version
        a.ask=lambda *args:got
        a.take_note([line])
        actual=[i.dropped for i in a.items]
        yield dict(key="/".join(map(str,(field,direction,size,case))),kind=case,words=line,normalized=target["need"],
              expected=want,actual=actual,correct=int(want==actual),revision=a.version-prior,kinds=" ".join(sorted(a.note_kinds)),
              budget=a.budget)
        if case=="new_budget":assert a.budget==950 and "budget" in a.note_kinds
        if case=="new_price":assert "price" in a.note_kinds


def evaluate(arms,make=trial):
    b.planning()
    import start_jasmine as stub
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=stub.Proxy
    ds,cs,more={},{},{}
    with patch.dict(sys.modules,{"src.agent.proxy_client":proxy}):
        for arm in arms:
            text=make(arm)
            assert len(text.encode())+89<900000
            m=types.ModuleType("trial"+arm)
            with patch.dict(sys.modules,{m.__name__:m}):
                exec(compile(text,"<trial>","exec",dont_inherit=True),m.__dict__)
                ds[arm]=list(old.revisions(m))
                cs[arm]=list(old.carts(m))
                more[arm]=list(examples(m))
            print(arm,len(text.encode()),b.digest(text.encode()),len(ds[arm]),sum(r["correct"] for r in ds[arm]),
                  len(more[arm]),sum(r["correct"] for r in more[arm]),flush=True)
    assert all(v==cs["B"] for v in cs.values())
    return ds,cs,more

if __name__=="__main__":
    if "--working" not in sys.argv:
        assert b.source("agent_v51.py")==b.approved()
    try:
        evaluate(("L0",))
    except AssertionError as error:
        import traceback
        frame=traceback.extract_tb(error.__traceback__)[-1]
        assert frame.name=="revisions" and frame.line.startswith("assert a.items[owner-1].dropped"),frame
        print("Rejected L0 at the first valid withdrawal",flush=True)
    else:
        raise AssertionError("The negative control failed to detect a missed withdrawal")
    ds,cs,more=evaluate(("B","J","L","JL"))
    for name,data in (("bounds.csv",ds),("bounds-extra.csv",more)):
        c.save(name,[dict(arm=k,**row) for k,v in data.items() for row in v],"--record" in sys.argv)
