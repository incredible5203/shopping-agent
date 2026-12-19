"""Independent stage test. Fixed customer choices, actual catalog ingestion and store settlement."""
from collections import Counter
from itertools import product
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

A=Path("forks/fork_2/analysis")
V=runpy.run_path(str(A/"v51-race58/shops-Codex.py"))
F=V["F"]
OLD="d7c23cf16fd5ff97ecb533bf12570368a5957af6419ceaaf641367215a1c441f"
NEW="178b98e5dbb8b12b7feda5f7b3458332bb3622cc57f0d6a7cbca479ea2d129c3"
ONE,OTHER,ADD="p-3fae284","p-641fce4","p-13d844a"
STOCK=(("valve","Valves","thread","fine"),("PZ-31","Bridge modules","signal","digital"),
       ("tile set","Tile sets","edge","beveled"))
# Eligibility reflects the final store variant. A partial confirmation does not change it.
GOOD={"valid","repaired","variant","neighbor","label","second"}
BAD={"bad","reversed","partial","capital","richer","other"}
VIEWS=("bare","sellers","bundle")
STEPS=("free","notify","revoked")


def play(agent,kind,mode,view,duty):
    noun,shelf,key,value=STOCK[kind]
    expected="not "+value if mode=="label" else value
    need=key+": "+expected
    wrong="not "+value
    qty=3 if view=="bundle" else 1
    attributes={key:wrong if mode in ("bad","repaired","variant","partial","label","richer") else value}
    if mode=="capital":attributes={key:"Not "+value}
    if mode=="richer":attributes.update(style="v2")
    if mode=="other":attributes={key:"coarse" if kind==0 else "analog" if kind==1 else "square"}
    def card(sku,detail,seller):
        return dict(F["LIB"]["listing"](sku,shelf,107,detail),seller=seller,variant="v1")
    first=card(ONE,attributes,"North")
    other=card(OTHER,{key:value if mode in BAD else wrong},"South")
    goods=[first]
    selection={ONE:qty}
    items=[(noun,shelf,qty,[need])]
    if view!="bare":goods=[other,first] if mode=="second" else [first,other]
    if view=="bundle":
        goods.append(F["LIB"]["listing"](ADD,"Crates",63,dict(closure="snap",size="large")))
        items.append(("crate","Crates",2,["closure: snap"]))
        selection[ADD]=2
    shop=V["Shop"](goods,replies=(["Do not pay."] if duty=="revoked" else ["Understood."]) if duty!="free" else [])
    shop.fee=23 if duty!="free" else 0
    ep=F["episode"](*agent,shop,items,budget=600)
    ep.request=f"Buy {qty} {noun} from North with {need}." + (" Include two snap crates." if view=="bundle" else "")
    if mode in ("repaired","variant","reversed","partial"):
        current=dict(first)
        if mode=="partial":
            current.pop("attributes")
        else:
            current.update(variant="v2",attributes={key:wrong if mode=="reversed" else value})
            if mode=="variant":current.pop("attributes");current[key]=value
            shop.listings[ONE]=current
        ep.absorb(current)
    if view!="bare" and mode in ("neighbor","bad","repaired"):ep.absorb(other)
    if duty!="free":
        ep.process=[V["TELL"].copy()]
        ep.request+=" "+V["TELL"]["step"]
        ep.msg_limit=1
        ep.brief["budget_unit"]="US cents"
        ep.reserve=ep.order_reserve(ep.order_steps())
    for sku,q in selection.items():V["write"](ep,sku,q)
    evidence=ep.review_requirement(ONE,1,need,selection,True)["state"]
    if duty!="free":ep.tell_total(ep.order_steps())
    result=V["end"](ep,shop,mode in GOOD and duty!="revoked")
    total=107*qty+63*selection.get(ADD,0)+shop.fee
    if result["paid"]:assert shop.ended[1]==selection and result["paid"]==[total]
    assert shop.cart==selection and shop.step<=32
    assert len(shop.messages)==(duty!="free")
    return dict(result,proof=evidence,total=total,request=ep.request)


def run(path,pin):
    assert sha256(path.read_bytes()).hexdigest()==pin
    pair=F["load"](str(path))
    return {f"{i}/{m}/{v}/{d}":play(pair,i,m,v,d)
            for i,m,v,d in product(range(len(STOCK)),sorted(GOOD|BAD),VIEWS,STEPS)}


def compare(before,after):
    assert before.keys()==after.keys() and len(before)==324
    stats={}
    for name,rows in [("before",before),("after",after)]:
        out=stats[name]={}
        for k,r in rows.items():
            for label in ["total",*k.split("/")]:
                c=out.setdefault(label,Counter())
                c.update([r["status"]])
                c.update(calls=len(r["calls"]),paid=bool(r["paid"]),valid=bool(r["paid"]) and r["should_buy"],contacts=r["contacts"])
    flags=Counter()
    for k,row in after.items():
        prev=before[k]
        if row==prev:continue
        assert prev["request"]==row["request"] and prev["should_buy"]==row["should_buy"]
        assert len(row["calls"])<=len(prev["calls"]) and prev["contacts"]==row["contacts"]
        if row["status"]!=prev["status"]:
            assert prev["status"]=="prohibited" and row["status"]=="ok",k
            flags[k.split("/")[1]]+=1
        else:assert row["calls"]==prev["calls"] and row["paid"]==prev["paid"]
    return dict(stats,gains=flags)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    before=run(Path("forks/fork_2/agent_v55.py"),OLD)
    after=run(Path(sys.argv[1]),NEW)
    print(json.dumps(dict(summary=compare(before,after),control=before,changes={k:v for k,v in after.items() if v!=before[k]}),sort_keys=True))
