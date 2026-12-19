"""Reconstruct v68 by visit key, then rerun the same stores with independent arms."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import zip_longest
from functools import lru_cache
import runpy,sys,json
P=Path("forks/fork_2/analysis/v68-plan")
load=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())
S=load("stores")
X=load("shelves")
B=S["B"]
H=S["H"]
PANELS=("shelves",*S["PANELS"])
OLD=read("stores")["shops"]|{"shelves":read("shelves")}

@lru_cache(None)
def original(shop):
    data=OLD[shop]
    rows=(data["u67"]["changes"] if shop=="shelves" else S["original"](shop))|data["qd"]["changes"]
    assert B["H"](rows)==data["qd"]["digest"]
    return rows

def work(job):
    root,shop,arm=job
    base=original(shop)
    if shop=="shelves":rows=X["work"]((root,arm,False))[1]
    elif shop=="travel":rows=S["T"]["run"]((root,arm,False))[1]
    elif shop=="kitchen":rows=S["X"]["work"]((root,arm,False))[1]
    else:
        delta=S["S"]["work"](job)[2]
        rows=S["S"]["original"](shop)|delta["changes"]
        assert B["H"](rows)==delta["digest"]
    assert rows.keys()==base.keys()
    if arm in ("layout","u68"):assert rows==base,(shop,arm)
    return shop,arm,B["compare"](base,rows)

def mixed(root,arm,db):
    pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
    shops=dict(travel=S["T"],kitchen=S["X"],shelves=X)
    plays={s:m["fixture"]() for s,m in shops.items()}
    ending=shops["travel"]["fixture"](True)
    base={s:original(s) if arm=="u68" else original(s)|db[s][arm]["changes"] for s in shops}
    count=0
    for group in zip_longest(*(reversed(m["cases"]()) for m in shops.values())):
        for shop,k in zip(shops,group):
            if k is None:continue
            key="/".join(map(str,k))
            play=ending if shop=="travel" and k[2]=="shared" else plays[shop]
            assert play(pair,*k)==base[shop][key],(arm,shop,key)
            count+=1
    return arm,count

def main(root,target):
    jobs=[]
    for shop in PANELS:
        arms=["layout",target]
        if target=="htcbyn":
            arms=[target]+(["b","y"] if shop in ("travel","tea") else [])
            jobs.extend((root,shop,a) for a in arms)
            continue
        if shop in ("shelves","travel","kitchen"):arms+=["u68","htc","s","x","v","sxv","blanket"]
        elif shop in ("audio","winter","tea"):arms+=["s","x","v","sxv"]
        jobs.extend((root,shop,a) for a in dict.fromkeys(arms))
    db={}
    with ProcessPoolExecutor(5) as pool:
        for shop,arm,row in pool.map(work,jobs):
            db.setdefault(shop,{})[arm]=row
            print(shop,arm,*[row["by"]["total"][k] for k in ("correct","gain","loss","new","charge","extra")],file=sys.stderr,flush=True)
        jobs=[pool.submit(mixed,root,a,db) for a in ("u68",target)]
        return dict(shops=db,alternating=dict(f.result() for f in jobs))

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
