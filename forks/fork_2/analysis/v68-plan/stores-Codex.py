"""Pair each frozen v67 visit with its isolated and combined candidate runs."""
from pathlib import Path
from itertools import zip_longest
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
A=Path("forks/fork_2/analysis")
P=A/"v67-plan"
C=A/"v67-build"
lib=lambda k,d=P:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda k,d=P:json.loads((d/(k+"-Codex.json")).read_bytes())
S=lib("stores")
B,H,I=S["B"],S["H"],S["I"]
T=lib("travel",C)
X=lib("kitchen")
PANELS=("travel","kitchen",*S["PANELS"])


def original(shop):
    if shop in ("travel","kitchen"):
        data=read(shop,C if shop=="travel" else P)
        base=data["u66"]["changes"]
        result=data["bfp"]
    else:
        base=S["original"](shop)
        result=read("stores")["shops"][shop]["bfp"]
    rows=base|result["changes"]
    assert B["H"](rows)==result["digest"]
    return rows


def work(job):
    root,shop,arm=job
    base=original(shop)
    if shop=="travel":rows=T["run"]((root,arm,False))[1]
    elif shop=="kitchen":rows=X["work"]((root,arm,False))[1]
    else:rows=S["original"](shop)|S["work"](job)[2]["changes"]
    assert rows.keys()==base.keys()
    if arm in ("layout","u67"):assert rows==base,(shop,arm)
    return shop,arm,B["compare"](base,rows)


def mixed(root,arm,db):
    pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
    shops=dict(travel=T,kitchen=X,lighting=S["L"])
    plays={s:m["fixture"]() for s,m in shops.items()}
    shared={s:shops[s]["fixture"](True) for s in ("travel","lighting")}
    base={s:original(s) if arm=="u67" else original(s)|db[s][arm]["changes"] for s in shops}
    count=0
    for group in zip_longest(*(reversed(m["cases"]()) for m in shops.values())):
        for shop,k in zip(shops,group):
            if k is None:continue
            key="/".join(map(str,k))
            play=shared[shop] if k[2]=="shared" else plays[shop]
            assert play(pair,*k)==base[shop][key],(arm,shop,key)
            count+=1
    return arm,count


def main(root):
    jobs=[(root,s,a) for s in PANELS for a in ("u67 layout d q qd broad".split() if s in ("travel","kitchen","lighting","audio") else ("layout","qd"))]
    db={}
    with ProcessPoolExecutor(4) as pool:
        for shop,arm,row in pool.map(work,jobs):
            db.setdefault(shop,{})[arm]=row
            print(shop,arm,row["by"]["total"],file=sys.stderr,flush=True)
        jobs=[pool.submit(mixed,root,a,db) for a in ("u67","qd")]
        return dict(shops=db,alternating=dict(f.result() for f in jobs))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
