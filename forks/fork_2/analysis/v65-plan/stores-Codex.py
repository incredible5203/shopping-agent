"""Cross the two readings on homogeneous and mixed inventories with immutable receipt labels."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import zip_longest
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
P=A/"v64-plan"
C=A/"v64-build"
lib=lambda k,d=P:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda k,d=P:json.loads((d/(k+"-Codex.json")).read_bytes())
S=lib("shops")
F=lib("film",C)
T=lib("tea")
B,H=S["B"],S["H"]
PANELS=("film","tea",*S["SHOPS"])
ARMS=("u64","v","q","vq","prefix","vqr")


def original(shop):
    if shop in ("film","tea"):
        data=read(shop,C if shop=="film" else P)
        base=data["u63"]["changes"]
        selected=data["clause" if shop=="film" else "ack64"]
    else:
        base=S["original"](shop)
        selected=read("shops")["shops"][shop]["ack64"]
    original=base|selected["changes"]
    assert B["H"](original)==selected["digest"]
    return original


def work(job):
    root,shop,arm=job
    if shop=="film":rows=F["run"]((root,arm,False))[1]
    elif shop=="tea":rows=T["work"]((root,arm,False))[1]
    else:
        past=S["original"](shop)
        rows=past|S["visit"]((root,shop,arm))[2]["changes"]
    base=original(shop)
    assert rows.keys()==base.keys()
    if arm=="u64":assert rows==base,shop
    return shop,arm,B["compare"](base,rows)


def alternate(root,arm,db):
    pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
    shops=dict(film=F,tea=T,gifts=S["G"],answers=S["Q"],mixed=S["M"],contracts=S["T"])
    plays={s:module["fixture"]() for s,module in shops.items()}
    for shop in ("film","gifts"):plays[shop+"-shared"]=shops[shop]["fixture"](True)
    base={s:original(s) if arm=="u64" else original(s)|db[s][arm]["changes"] for s in shops}
    count=0
    for group in zip_longest(*(reversed(m["cases"]()) for m in shops.values())):
        for shop,k in zip(shops,group):
            if k is None:continue
            if shop=="tea":k=(*k[:3],k[3]+"-"+k[4])
            key="/".join(map(str,k))
            play=plays[shop+"-shared" if k[2]=="shared" else shop]
            assert play(pair,*k)==base[shop][key],(arm,key)
            count+=1
    return count


def main(root):
    jobs=[(root,s,a) for s in PANELS for a in (ARMS if s in ("film","tea") else ("vq",))]
    db={}
    with ProcessPoolExecutor(4) as pool:
        for shop,arm,row in pool.map(work,jobs):
            db.setdefault(shop,{})[arm]=row
            print(shop,arm,row["by"]["total"],file=sys.stderr,flush=True)
    for shop in ("film","tea"):
        assert db[shop]["vq"]==db[shop]["vqr"]
    return dict(shops=db,alternating={a:alternate(root,a,db) for a in ("u64","vq")})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
