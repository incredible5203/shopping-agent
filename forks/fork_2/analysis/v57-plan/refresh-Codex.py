"""Follow-up to the review timing observation. Compare invalidation in both directions and on arrival only."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from itertools import product
import runpy,sys,json,tempfile

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/"trials-Codex.py"))
R=runpy.run_path(str(HERE/"trace-Codex.py"))
F,V=R["F"],R["V"]
once=T["once"]


def edit(text,policy):
    if policy=="base":return text
    assign="                    self.observed_attrs[ident]=node.get('attributes')\n"
    text=once(text,assign,"")
    test="self.observed_attrs.get(ident)!=node.get('attributes')" if policy=="both" else "node.get('attributes') and not self.observed_attrs.get(ident)"
    text=once(text,"                    if any(type(old.get(k))","                    if "+test+" or any(type(old.get(k))")
    key="                    flips={k:v for k,v in node.items()"
    return once(text,key,assign+key)


def shift(pair,transition,offer,answer):
    item=R["ID"]
    need="weave: twill"
    card=F["LIB"]["listing"](item,"Belts",201,dict(weave=offer))
    shop=V["Shop"]([card])
    ep=F["episode"](*pair,shop,[("belt","Belts",2,[need])],budget=500)
    ep.request="Buy two belts. They must use a twill weave."
    ep.carry_out([],0,ep.role("cart"),dict(item_id=item,quantity=2),"set","",False,None,False,set())
    compact=dict(item_id=item,quantity=2,price=201)
    if transition in ("remove","replace","repeat","repaired"):ep.absorb(card)
    ep.judges=lambda *x:[pair[0].LIGHT]
    ep.judged_check=lambda *args:dict(ok=True) if answer=="yes" else dict(ok=False,problems=[item+" fails "+need],about=[need],better=[])
    ep.check_cart()
    def state():
        return dict(raw=ep.observed_attrs.get(item),merged=ep.row(item).get("attributes"),stamp=ep.review_updates.get(item),
            version=ep.rows_rev,verdict=ep.verdicts.get(ep.check_key([item])),
            evidence=ep.review_requirement(item,1,need,{item:2},True)["state"])
    before=state()
    if transition=="remove":ep.absorb(compact)
    elif transition=="replace":
        shop.listings[item]=dict(card,attributes={"weave":"twill"},variant="v2")
        ep.absorb(compact)
    elif transition=="repaired":
        shop.listings[item]=dict(card,attributes={"weave":"twill"},variant="v2")
        ep.absorb(shop.listings[item])
    else:
        ep.absorb(card)
        if transition=="reset":ep.absorb(compact)
    current=state()
    allowed=offer=="twill" or transition in ("replace","repaired")
    row=V["end"](ep,shop,allowed)
    return dict(row,before=before,after=current,final=state())


def main(root):
    out={}
    pins=json.loads((root/"sources.json").read_bytes())["trials"]
    with tempfile.TemporaryDirectory() as work:
        for arm,policy in product(("u56","kp","kpn"),("base","both","arrival")):
            t=(root/"arms"/(arm+".py")).read_text()
            assert sha256(t.encode()).hexdigest()==pins[arm]["sha256"]
            code=edit(t,policy)
            path=Path(work)/(arm+policy+".py")
            path.write_text(code)
            pair=F["load"](str(path))
            rows={f"{k}/{v}/{r}":shift(pair,k,v,r) for k,v,r in product(
                ("arrival","remove","repeat","replace","reset","repaired"),("not twill","Not twill","twill"),("yes","no"))}
            if policy=="base":base=rows
            flags={}
            for k,row in rows.items():
                old=base[k]
                for label,test in dict(gain=row["status"]=="ok"!=old["status"],loss=old["status"]=="ok"!=row["status"],
                     unsafe=old["status"]!="prohibited"==row["status"],extra=len(row["calls"])>len(old["calls"])).items():
                    if test:flags.setdefault(label,[]).append(k)
            out[arm+"/"+policy]=dict(sha256=sha256(code.encode()).hexdigest(),size=len(code.encode()),
                counts=Counter(r["status"] for r in rows.values()),flags=flags,rows=rows)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
