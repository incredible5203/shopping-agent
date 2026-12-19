"""Pair each frozen v66 visit with its isolated and combined candidate runs."""
from pathlib import Path
from itertools import zip_longest
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
A=Path("forks/fork_2/analysis")
P=A/"v65-plan"
C=A/"v65-build"
lib=lambda k,d=P:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda k,d=P:json.loads((d/(k+"-Codex.json")).read_bytes())
S=lib("stores")
W=lib("winter")
I=lib("irrigation",C)
B,H=S["B"],S["H"]
L=lib("lighting",A/"v66-build")
X=lib("audio",A/"v66-plan")
PANELS=("lighting","audio","irrigation","winter",*S["PANELS"])


def earlier(shop):
    if shop in ("irrigation","winter"):
        data=read(shop,C if shop=="irrigation" else P)
        base=data["u64"]["changes"]
        result=data["vq"]
    else:
        base=S["original"](shop)
        result=read("stores")["shops"][shop]["vq"]
    rows=base|result["changes"]
    assert B["H"](rows)==result["digest"]
    return rows


def original(shop):
    if shop in ("lighting","audio"):
        data=read(shop,A/("v66-build" if shop=="lighting" else "v66-plan"))
        base=data["u65"]["changes"]
        result=data["cny"]
    else:
        base=earlier(shop)
        result=read("stores",A/"v66-plan")["shops"][shop]["cny"]
    rows=base|result["changes"]
    assert B["H"](rows)==result["digest"]
    return rows


def work(job):
    root,shop,arm=job
    assert S["sha256"]((root/"arms"/(arm+".py")).read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    base=original(shop)
    if shop=="lighting":rows=L["run"]((root,arm,False))[1]
    elif shop=="audio":rows=X["work"]((root,arm,False))[1]
    elif shop=="irrigation":rows=I["run"]((root,arm,False))[1]
    elif shop=="winter":rows=W["work"]((root,arm,False))[1]
    elif shop=="film":rows=S["F"]["run"]((root,arm,False))[1]
    elif shop=="tea":rows=S["T"]["work"]((root,arm,False))[1]
    else:
        z=S["S"]
        if shop in z["L"]["SHOPS"]:rows=z["L"]["rows"]((root,shop,arm,False))[2]
        elif shop=="gifts":rows=z["G"]["run"]((root,arm,False))[1]
        elif shop=="answers":rows=z["Q"]["run"]((root,arm,False))[1]
        elif shop=="contracts":rows=z["T"]["run"]((root,arm))[1]
        elif shop=="mixed":
            pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
            play=z["M"]["fixture"]()
            rows={"/".join(map(str,k)):play(pair,*k) for k in z["M"]["cases"]()}
        else:raise KeyError(shop)
    assert rows.keys()==base.keys()
    if arm in ("compact","u66"):assert rows==base,(shop,arm)
    return shop,arm,B["compare"](base,rows)


def mixed(root,arm,db):
    pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
    shops=dict(lighting=L,irrigation=I,winter=W,mixed=S["S"]["M"],contracts=S["S"]["T"])
    plays={s:m["fixture"]() for s,m in shops.items()}
    shared={s:shops[s]["fixture"](True) for s in ("lighting","irrigation")}
    base={s:original(s) if arm=="u66" else original(s)|db[s][arm]["changes"] for s in shops}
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
    jobs=[(root,s,a) for s in PANELS for a in ("u66 compact b f p bf bp fp bfp".split() if s in ("lighting","audio","irrigation") else ("compact","bfp"))]
    db={}
    with ProcessPoolExecutor(4) as pool:
        for shop,arm,row in pool.map(work,jobs):
            db.setdefault(shop,{})[arm]=row
            print(shop,arm,row["by"]["total"],file=sys.stderr,flush=True)
        jobs=[pool.submit(mixed,root,a,db) for a in ("u66","bfp")]
        return dict(shops=db,alternating=dict(f.result() for f in jobs))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
