"""Play old store inventories again. Only compare with the actual frozen program's keyed results."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import zip_longest
import sys,runpy,json
A=Path("forks/fork_2/analysis")
P=A/"v63-plan"
C=A/"v63-build"
lib=lambda k,d=P:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda k,d=P:json.loads((d/(k+"-Codex.json")).read_bytes())
G=lib("gifts",C)
L=lib("panels")
B=G["B"]
H=G["H"]
Q=lib("answers")
M=lib("mixed")
T=lib("contracts")
SHOPS=("gifts","answers","mixed","contracts",*L["SHOPS"])


def original(shop):
    if shop in L["SHOPS"]:
        src=read(shop,L["C"] if shop in ("hardware","horizons") else L["P"])
        base=src["u61"]["changes"]|src["am"]["changes"]
        report=read("panels")[shop]["scope"]
    else:
        db=read(shop,C if shop=="gifts" else P)
        base=db["u62"]["changes"]
        report=db["cited" if shop=="gifts" else "scope"]
    rows=base|report["changes"]
    assert B["H"](rows)==report["digest"]
    return rows


def visit(job):
    root,shop,arm=job
    path=root/"arms"/(arm+".py")
    assert G["sha256"](path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    if shop in L["SHOPS"]:data=L["rows"]((root,shop,arm,False))[2]
    elif shop=="gifts":data=G["run"]((root,arm,False))[1]
    elif shop=="answers":data=Q["run"]((root,arm,False))[1]
    elif shop=="contracts":data=T["run"]((root,arm))[1]
    elif shop=="mixed":
        pair=H["L"]["load"](str(path))
        play=M["fixture"]()
        data={"/".join(map(str,k)):play(pair,*k) for k in M["cases"]()}
    base=original(shop)
    assert set(base)==set(data)
    if arm in ("packed","u63"):assert base==data
    return shop,arm,B["compare"](base,data)


def alternate(root,arm,db):
    pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
    shops=dict(gifts=G,answers=Q,mixed=M,contracts=T)
    play={s:lib["fixture"]() for s,lib in shops.items()}
    play["shared"]=G["fixture"](True)
    base={s:original(s)|db[s][arm]["changes"] for s in shops}
    count=0
    for group in zip_longest(*(reversed(lib["cases"]()) for lib in shops.values())):
        for shop,k in zip(shops,group):
            if k is None:continue
            key="/".join(map(str,k))
            assert play["shared" if k[2]=="shared" else shop](pair,*k)==base[shop][key],(arm,key)
            count+=1
    return count


def main(root):
    jobs=[(root,s,a) for s in SHOPS for a in (("u63","packed","ack64","early","active") if s in ("gifts","answers","mixed","contracts") else ("packed","ack64"))]
    db={}
    with ProcessPoolExecutor(4) as pool:
        for s,a,row in pool.map(visit,jobs):
            db.setdefault(s,{})[a]=row
            print(s,a,row["by"]["total"],file=sys.stderr,flush=True)
    return dict(shops=db,alternating={a:alternate(root,a,db) for a in ("u63","ack64")})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
