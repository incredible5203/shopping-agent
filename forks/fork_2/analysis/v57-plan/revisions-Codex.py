"""Challenge the price carry-forward intervention using explicit replacement, withdrawal and partial assent."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy

A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v48-build/independent-Codex.py"))
Q="Should I place your order?"
REQUEST="I need to sign off before you pay. Do not check out if the total exceeds {less} US cents."
REPLIES={
    "unchanged":("Please pay now.",False),
    "instruction":("My instructions remain unchanged.",False),
    "limited":("I approve this order. Please pay now.",False),
    "price":("I withdraw my price limit. Please pay now.",True),
    "prior":("I withdraw my prior condition. Please pay now.",True),
    "new":("I withdraw my prior condition. Please pay if it is at most 4400 US cents.",True),
    "tighter":("I withdraw my prior condition. Please pay if it is under 203 US cents.",False),
    "aside":("The inscription is ‘I withdraw my price limit’.",False),
    "delay":("I prefer blue. Hold off on payment.",False),
}


def run(file,policy):
    pair=I["SHOP"]["load"](str(file))
    cls=pair[0].Loom
    old=cls.note_reply
    def reply(ep,*args,**kw):
        cap=getattr(ep,"pay_term",None)
        r=old(ep,*args,**kw)
        if cap and not getattr(ep,"pay_term",None):ep.pay_term=cap
        return r
    if policy:cls.note_reply=reply
    cases={k:(REQUEST,"buy" if ok else "prepare",(Q,answer)) for k,(answer,ok) in REPLIES.items()}
    fn=I["exercise"]
    fn.__globals__["CASES"]=cases
    try:
        return {f"{c}/{n}/{b}/{route}/{short}":fn(pair,c,n,b,route,short)
                for c,n,b,route,short in product(cases,(1,3),(0,1),("direct","finish"),(0,1))}
    finally:cls.note_reply=old


def main(root):
    path=root/"arms/kp.py"
    base=run(path,False)
    alt=run(path,True)
    result={}
    for k,data in (("normal",base),("carry",alt)):
        groups={}
        for name,row in data.items():
            prev=base[name]
            for group in ("total",name.split("/")[0]):
                c=groups.setdefault(group,Counter())
                c.update(row["errors"])
                c.update(cases=1,correct=not row["errors"],gain=bool(prev["errors"] and not row["errors"]),
                         loss=bool(not prev["errors"] and row["errors"]),extra=row["public"]["steps"]>prev["public"]["steps"])
        result[k]=dict(groups=groups,rows={name:row for name,row in data.items() if k=="normal" or row!=base[name]})
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
