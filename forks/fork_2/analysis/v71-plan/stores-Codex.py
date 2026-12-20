"""Run full store fixtures against the exact v70 records and cross-check isolated histories."""
from pathlib import Path
from functools import lru_cache
import runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
from concurrent.futures import ProcessPoolExecutor
from itertools import zip_longest
import sys,json
A=Path("forks/fork_2/analysis")
P=A/"v70-plan"
C=A/"v70-build"
load=lambda k,d=P:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda k,d=P:json.loads((d/(k+"-Codex.json")).read_bytes())
S=load("stores")
X=load("press")
W=load("optics",C)
B=S["B"]
H=S["H"]
PANELS=(*S["PANELS"],"press","optics")
OLD=read("stores")["shops"]|{"press":read("press")["programs"],"optics":read("optics",C)["programs"]}
@lru_cache(None)
def original(shop):
    data=OLD[shop]
    rows=(data["u69"]["changes"] if shop in ("press","optics") else S["original"](shop))|data["cgqvprdt"]["changes"]
    assert B["H"](rows)==data["cgqvprdt"]["digest"]
    return rows

def work(job):
    root,shop,arm=job
    base=original(shop)
    if shop in ("press","optics","music","fountain"):
        fixture=dict(press=X,optics=W,music=S["X"],fountain=S["W"])[shop]
        rows=fixture["run"]((root,arm,False))[1]
    elif shop=="shelves":
        rows=S["S"]["X"]["work"]((root,arm,False))[1]
    else:
        delta=S["work"](job)[2]
        rows=S["original"](shop)|delta["changes"]
        assert B["H"](rows)==delta["digest"]
    assert rows.keys()==base.keys()
    if arm in ("layout","shared","u70"):assert rows==base,(shop,arm)
    return shop,arm,B["compare"](base,rows)

def mixed(root,arm,db):
    pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
    shops=dict(travel=S["S"]["S"]["T"],shelves=S["S"]["X"],music=S["X"],fountain=S["W"],press=X,optics=W)
    plays={s:m["fixture"]() if "fixture" in m else m["play"]() for s,m in shops.items()}
    endings={s:(m["fixture"] if "fixture" in m else m["play"])(True) for s,m in shops.items() if s!="shelves"}
    base={s:original(s) if arm=="u70" else original(s)|db[s][arm]["changes"] for s in shops}
    count=0
    cases=lambda m:m["cases"]() if callable(m["cases"]) else m["cases"]
    for group in zip_longest(*(reversed(cases(m)[::3]) for m in shops.values())):
        for shop,k in zip(shops,group):
            if k is None:continue
            key="/".join(map(str,k))
            play=endings[shop] if shop in endings and k[2]=="shared" else plays[shop]
            assert play(pair,*k)==base[shop][key],(arm,shop,key)
            count+=1
    return arm,count

def main(root,target):
    db={}
    with ProcessPoolExecutor(5) as pool:
        for shop,arm,row in pool.map(work,[(root,s,target) for s in PANELS]):
            db.setdefault(shop,{})[arm]=row
            print(shop,arm,*[row["by"]["total"][k] for k in ("correct","gain","loss","new","charge","extra")],file=sys.stderr,flush=True)
        jobs=[pool.submit(mixed,root,a,db) for a in ("u70",target)]
        return dict(shops=db,alternating=dict(f.result() for f in jobs))

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
