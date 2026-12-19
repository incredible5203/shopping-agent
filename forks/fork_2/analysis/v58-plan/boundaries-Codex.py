"""Independent application of the two money readers and the opening grammar."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy

A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(Path(__file__).with_name("bills-Codex.py")))
L=B["I"]["L"]
N=runpy.run_path(str(A/"v57-plan/clauses-Codex.py"))
F=N["F"]
CASES={
    "base":("{limit}",True),
    "sign":("I need to sign off before you pay. {limit}",True),
    "basket":("Prepare my basket. {limit}",True),
    "cart":("{limit} Prepare my cart.",True),
    "explicit":("Prepare my basket. {limit} I need to sign off before you pay.",True),
    "quoted":('Print "{limit}" on the package.',False),
    "foreign":("Prepare my basket. {limit}",False),
    "waiver":("{limit} I withdraw my price limit. Pay now.",False),
    "partial":("Prepare my cart. For postage only, {limit}",False),
    "other":("Prepare my basket. The seller said {limit}",False),
    "two":("{limit} Prepare my cart. Do not check out if the total exceeds 709 US cents.",True),
    "condition":("{limit} Only if the vendor is outside the area.",False),
}
CLOCK=("after breakfast","after lunch","after dinner","after work","next week","next month","tomorrow","tonight")


def measure(path):
    pair=F["load"](str(path))
    out={}
    for n,verb,name in product((1,2),("pay","check out"),CASES):
        items=B["STOCK"][:n]
        cards=[F["LIB"]["listing"](sku,shelf,cost,dict(material="oak",finish="matte")) for sku,_,shelf,cost in items]
        clause=f"Do not {verb} if the total exceeds 741 "+("Canadian" if name=="foreign" else "US")+" cents."
        template,active=CASES[name]
        text="Order "+" and ".join("one "+item[1] for item in items)+". "+template.format(limit=clause)
        ep,store=L["start"](pair,[(x[1],x[2]) for x in items],cards,text,[],budget=950)
        cap=709 if name=="two" else 741
        out[f"{name}/{verb}/{n}"]=dict(query=text,expected=[cap,False] if active else None,
                                            actual=list(ep.pay_term) if ep.pay_term else None,scope=ep.mandate)
        assert not store.calls
    return out


def phrases(path):
    pair=F["load"](str(path))
    data={}
    for time in CLOCK:
        env=N["trial"].__globals__
        env["PAY"]={"dated":(f"I'll arrange my own payment {time}.")}
        for name,row in N["trial"](pair[0]).items():data[time+"/"+name]=row
    return data


def main(root,arms):
    out={}
    for arm in arms:
        path=root/"arms"/(arm+".py")
        rows=measure(path)
        timed=phrases(path)
        if arm=="u57":base=rows
        flags=Counter()
        for k,r in rows.items():
            prior=base[k]
            flags.update(correct=r["actual"]==r["expected"],gain=prior["actual"]!=r["expected"]==r["actual"],
                         loss=prior["actual"]==r["expected"]!=r["actual"],scope=prior["scope"]!=r["scope"])
        out[arm]=dict(counts=flags,rows=rows,clock=len(timed),errors=[k for k,r in timed.items() if r["actual"]!=r["expected"]])
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
