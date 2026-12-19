"""Counterfactual model reading repair. Never pass the fixture's target or mode into the parser."""
from pathlib import Path
from collections import Counter
import runpy,re,json,sys
B=runpy.run_path(str(Path(__file__).with_name("brief-Codex.py")))
I=B["I"]
NUMBERS=dict(one=1,two=2,three=3,four=4,five=5)
UNITS={"pack","box","bundle","pair","set","case","carton","roll","kit"}
RULES=(r"(?:please )?(?:do not|don't) (?:change|edit|modify) (?:my|the) (?:cart|basket)",
       r"(?:please )?(?:do not|don't|never) (?:pay|check out)",
       r"i(?: will|'ll) (?:pay(?: for (?:it|this|the order))?|cover the (?:bill|cost)) myself(?: (?:tonight|tomorrow|after (?:lunch|dinner|work)))?")


def counts(query,items,strict=True):
    head,*tail=re.split(r"[.!]+\s+"," ".join(query.lower().replace("’","'").split()).rstrip(".!"))
    if strict and any(not any(re.fullmatch(rule,part) for rule in RULES) for part in tail):return
    match=re.fullmatch(r"(?:please )?(?:buy|order) (.+)",head)
    if not match or not items:return
    parts=match[1].split(" and ")
    if len(parts)!=len(items):return
    out=[]
    for phrase,item in zip(parts,items,strict=True):
        name=str(item.get("name") or "").strip().lower()
        if not re.fullmatch(r"[a-z]+(?: [a-z]+){0,3}",name):return
        if strict and set(name.split())&UNITS:return
        number,_,noun=phrase.partition(" ")
        n=NUMBERS.get(number,int(number) if re.fullmatch("[1-9]",number) else 0)
        if not n or noun!=name+"s"*(n>1):return
        out.append(n)
    return out


def repair(query,items):
    proposed=counts(query,items)
    if proposed:
        for i,n in zip(items,proposed,strict=True):i["quantity"]=n


def main(root):
    # These examples have correct model readings. Only the matching customer instruction may replace one.
    controls=[
        ("Please buy one file! Actually buy three files instead.","file",3),
        ("Buy two files. Change that to one.","file",1),
        ("Buy three wedges. Only one if delivery costs extra.","wedge",1),
        ("Buy one tray. I already have one, so get two instead.","tray",2),
        ("Buy five hooks. I meant three.","hook",3),
        ("Buy one file and a wedge.","file",1),
        ("Buy one 12-pack.","12-pack",1),
        ("Buy three pairs of gloves.","glove",3),
        ("Buy one set.","set",1),
        ("Please buy two rolls of tape.","tape",2),
        ("Buy three 3M hooks.","3M hook",3),
        ('The label reads "Buy three files". Order one instead.',"file",1),
        ("Order 2 trays. Do not pay.","tray",2),
        ("Buy four wedges. Do not edit the cart.","wedge",4),
        ("Buy one hook.","hook",1),
    ]
    edges=[]
    for query,name,correct in controls:
        items=[dict(name=name,quantity=correct)]
        edges.append(dict(text=query,quantity=correct,head=counts(query,items,False),strict=counts(query,items)))
    old=json.loads((root/"brief.json").read_bytes())["u55"]["rows"]
    pair=I["X"]["F"]["load"](str(root/"arms/u55.py"))
    delta,totals={},{}
    for k,prior in sorted(old.items()):
        world,case,view,mode=k.split("/")
        row=B["probe"](pair,world,case,view,mode,repair)
        if row!=prior:delta[k]=row
        st=totals.setdefault(mode,Counter())
        st.update(cases=1,correct=not row["errors"],gain=prior["errors"]!=[] and not row["errors"],
                  loss=not prior["errors"] and bool(row["errors"]),extra=len(row["calls"])>len(prior["calls"])
                       or len(row["models"])>len(prior["models"]))
        st.update(row["errors"])
    return dict(controls=edges,totals=totals,changes=delta)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
