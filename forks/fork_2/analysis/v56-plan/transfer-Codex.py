"""Additional properties, owners, literal negatives and correction order on independent records."""
from pathlib import Path
from collections import Counter
from itertools import product
import sys,runpy,json

M=runpy.run_path(str(Path(__file__).with_name("review-Codex.py")))
V,F=M["V"],M["F"]
TESTS=(("glove","Gloves","material","wool"),("handle","Handles","color","navy"),
       ("mat","Mats","pattern","striped"),("sensor","Sensors","power","solar"))
STATES=("match","negative","other","unknown","quoted","upper","corrected","reversed","sibling")


def one(pair,idx,state,many,mode):
    name,shelf,prop,value=TESTS[idx]
    sku,alt="p-baef836","p-eeaaf34"
    wanted="not "+value if state=="quoted" else value
    need=prop+": "+wanted
    data={prop:"not "+value}
    if state in ("match","reversed","sibling"):data={prop:value}
    if state=="upper":data={prop:"Not "+value}
    if state=="other":data={"packaging":"not "+value,prop:value}
    if state=="unknown":data={"packaging":"not "+value}
    eligible=state in ("match","other","quoted","corrected","sibling")
    cards=[F["LIB"]["listing"](sku,shelf,112,data),F["LIB"]["listing"](alt,"Clasps",51,{prop:"not "+value})]
    store=V["Shop"](cards)
    items=[(name,shelf,2,[need])]
    if many:items.append(("clasp","Clasps",1,[]))
    ep=F["episode"](*pair,store,items,budget=400)
    ep.request=f"Buy two {name}s. Required {need}."+(" Buy a clasp too." if many else "")
    if state in ("corrected","reversed"):
        current=dict(cards[0],attributes={prop:value if state=="corrected" else "not "+value})
        store.listings[sku]=current
        ep.absorb(current)
    if state=="sibling":ep.absorb(cards[1])
    V["write"](ep,sku,2)
    if many:V["write"](ep,alt,1)
    if mode!="none":
        ep.judges=lambda *x:[pair[0].LIGHT]
        ep.judged_check=lambda *args:dict(ok=True) if mode=="yes" else dict(ok=False,problems=[sku+" fails "+need],about=[need],better=[])
        ep.check_cart()
    return V["end"](ep,store,eligible)


def main(root):
    records={}
    for arm in ("u55","c"):
        pair=F["load"](str(root/"arms"/(arm+".py")))
        rows={f"{i}/{s}/{m}/{v}":one(pair,i,s,m,v) for i,s,m,v in product(range(len(TESTS)),STATES,(0,1),("none","yes","no"))}
        if arm=="u55":base=rows
        flags=Counter()
        for k,r in rows.items():
            if base[k]!=r:
                assert base[k]["status"]=="prohibited" and r["status"]=="ok",k
                assert len(r["calls"])<=len(base[k]["calls"])
                flags[k.split("/")[1]]+=1
        records[arm]=dict(counts=Counter(t["status"] for t in rows.values()),gains=flags,
                          rows={k:v for k,v in rows.items() if arm=="u55" or v!=base[k]})
    return records


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
