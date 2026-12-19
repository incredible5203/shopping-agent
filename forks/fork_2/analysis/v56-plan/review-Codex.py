"""Independent, prelabelled product facts and simulated review votes. Exercise the final store action."""
from collections import Counter
from itertools import product
from pathlib import Path
import runpy,sys,json
A=Path("forks/fork_2/analysis")
V=runpy.run_path(str(A/"v51-race58/shops-Codex.py"))
F=V["F"]
ONE,OTHER,THIRD="p-d373a52","p-af53e22","p-3666d1a"
# A missing or ambiguous required fact needs verification before a purchase.
FACTS={
    "exact":("finish: satin",dict(finish="satin"),True),
    "contradiction":("finish: satin",dict(finish="gloss"),False),
    "missing":("finish: satin",dict(shape="oval"),False),
    "scope":("finish: satin",dict(surface="satin",finish="matte"),False),
    "negated":("finish: satin",dict(finish="not satin"),False),
    "phrase":("finish: satin",dict(finish="silver satin"),True),
    "equivalent":("width: 10 cm",dict(width="100 mm"),True),
    "different":("width: 10 cm",dict(width="100 cm"),False),
    "unit":("width: 10 cm",dict(width="10"),False),
    "quantity":("pack size: 2",{"pack size":"12"},False),
    "alias":("color: grey",dict(colour="gray"),True),
    "unrelated":("color: grey",dict(colour="black",lining="grey"),False),
    "multiple":("color: red",dict(color="red and white"),True),
    "homonym":("material: leather",dict(material="synthetic leather"),False),
}
WORLDS=("single","quantity","mixed","compound")
VOTES=("none","accept","reject","unread","unbound")


def case(pair,w,fact,vote,depth):
    need,details,eligible=FACTS[fact]
    if depth=="extra":details=dict(details,series="D")
    qty=3 if w=="quantity" else 1
    goods=[(ONE,"Trays",122,dict(details))]
    items=[("tray","Trays",qty,[need])]
    targets={ONE:qty}
    if w in ("mixed","compound"):
        goods.extend([(OTHER,"Hooks",98,dict(finish="satin")),(THIRD,"Rods",122,dict(finish="satin"))])
    if w=="compound":
        items.append(("hook","Hooks",2,["finish: satin"]))
        targets[OTHER]=2
    store=V["Shop"]([F["LIB"]["listing"](*g) for g in goods])
    ep=F["episode"](*pair,store,items,budget=950)
    ep.request="Buy the tray with "+need+(". Buy two satin hooks too." if w=="compound" else ".")
    if w=="quantity":ep.request="Buy three trays with "+need+"."
    if fact=="multiple":ep.request+=" Red can be one of several colors."
    if fact=="homonym":ep.request+=" Leather means real animal hide."
    for line,n in targets.items():V["write"](ep,line,n)
    evidence=ep.review_requirement(ONE,1,need,targets,True)
    result=[]
    if vote!="none":
        def judge(*args):
            result.append(vote)
            if vote=="unread":return {}
            if vote=="accept":return dict(ok=True)
            if vote=="unbound":return dict(ok=False,problems=["Unsuitable."],about=[""],better=[])
            return dict(ok=False,problems=[ONE+" fails "+need],about=[need],better=[])
        ep.judges=lambda *x:[pair[0].LIGHT]
        ep.judged_check=judge
        ep.check_cart()
        assert result==[vote],(w,fact,vote,result)
    outcome=V["end"](ep,store,eligible)
    if outcome["paid"]:assert store.ended[1]==targets and outcome["paid"]==[sum(store.listings[k]["price"]*v for k,v in targets.items())]
    return dict(status=outcome["status"],paid=bool(outcome["paid"]),eligible=eligible,proof=evidence["state"],
                stop=outcome["blocked"],calls=outcome["calls"],review=result,visible=ep.fact_keys(ONE),full=ONE in ep.full)


def main(path):
    pair=F["load"](str(path))
    data,totals={},{}
    for depth,w,f,v in product(("original","extra"),WORLDS,FACTS,VOTES):
        entry=data[f"{depth}/{w}/{f}/{v}"]=case(pair,w,f,v,depth)
        for k in (v,w+"/"+v,f+"/"+v,depth+"/"+v):
            totals.setdefault(k,Counter()).update([entry["status"]])
    return dict(totals=totals,rows=data)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
