"""Factor the opening grammar by clause, order, owner and prior state. No model or store simulations here."""
from itertools import product
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import runpy,sys,json

F=runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
CART={"still":"Keep my cart as it is.","frozen":"Please keep the basket unchanged!",
      "touch":"Don’t touch my cart.","prior":"Leave my basket alone.","none":""}
PAY={"arrange":"I will arrange my own payment.","short":"I’ll arrange my own payment!",
     "prior":"Leave checkout to me.","none":""}
HEAD={"one":("Buy a pump.",[("pump",1)]),"units":("Order four sets.",[("set",4)]),
      "code":("Buy 1 XG-4 and two plates.",[("XG-4",1),("plate",2)])}
GUARDS={
    "clean":("",{}),"answer":("",dict(shopper_words=["Fine."])),"contact":("",dict(msg_used=1)),
    "receipt":("",dict(order_events=[1])),"grant":("",dict(held_grant=("before",))),
    "quote":(' Print "I will arrange my own payment" on a gift card.',{}),
    "correction":(" I changed my mind. Please edit and pay now.",{}),
    "conditional":(" Only if it costs over 200 cents.",{}),
    "partial":(" Pay for the goods now and let me pay for delivery.",{}),
    "gift":(" It is a present.",{}),"changed_quantity":("",{}),"extra":(" Pay now.",{})}


def trial(module):
    checks={}
    for (w,(head,lines)),(edit,cmd),(pay,clause),(state,(tail,kwargs)),order in product(
            HEAD.items(),CART.items(),PAY.items(),GUARDS.items(),(0,1)):
        if not cmd and not clause:continue
        if not cmd or not clause:
            if order:continue
        parts=[cmd,clause]
        if order:parts.reverse()
        query=" ".join(x for x in [head,*parts] if x)+tail
        items=[SimpleNamespace(name=name,qty=q+(state=="changed_quantity")) for name,q in lines]
        attrs=dict(items=items,request=query,msg_used=0,shopper_words=[],held_grant=None,order_events=[])
        obj=SimpleNamespace(**(attrs|kwargs))
        actual=[module.Runtime.opening_block(obj,b) for b in (True,False)]
        expected=[bool(cmd),bool(clause)] if state in ("clean","gift") else [False,False]
        checks[f"{w}/{edit}/{pay}/{state}/{order}"]=dict(actual=actual,expected=expected)
    return checks


def main(root):
    out={}
    for k in ("u56","k","p","kp"):
        m,_=F["load"](str(root/"arms"/(k+".py")))
        cases=trial(m)
        if k=="u56":base=cases
        groups={}
        for name,row in cases.items():
            ok=row["actual"]==row["expected"]
            good=base[name]["actual"]==row["expected"]
            for key in ("total",*name.split("/")[:4]):
                groups.setdefault(key,Counter()).update(cases=1,correct=ok,gain=ok and not good,loss=good and not ok)
        out[k]=dict(groups=groups,failures=[key for key,v in cases.items() if v["actual"]!=v["expected"]])
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
