"""Compare complete v67 trial histories by key with the exact selected v61 baseline."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import sys,json,runpy
P=Path("forks/fork_2/analysis/v61-plan")
lib=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())
E,C,Bill,R=map(lib,("stores","ceramics","bills","reserve"))
B=C["B"]
H=B["H"]
SHOPS="bakery ceramics art limits confirm outdoor continuity bills reserve".split()


def continuity(root,arm):
    from collections import Counter
    t=E["T"]
    P,B,read,L,C,Ear,H,digest,sha256=[t[k] for k in ("P","B","read","L","C","E","H","digest","sha256")]
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    result={}
    old=read(P,"lifecycle")
    for mode in ("control","sticky","clear"):
        rows=json.loads(json.dumps(L["run"](path,mode)))
        before=old["control"]["changes"]|old[mode]["changes"]
        fixed={k:r for k,r in old["sticky"]["changes"].items() if k.startswith("withdrawal/")}
        assert len(fixed)==4 and all(not row["errors"] for row in fixed.values())
        assert rows==before|fixed
        summary=Counter()
        for key,row in rows.items():
            b=before[key]["errors"]
            e=row["errors"]
            summary.update(e)
            summary.update(cases=1,correct=not e,valid=bool(row["public"]["receipt"] and not e),
                           gains=bool(b and not e),losses=bool(not b and e),new=bool(set(e)-set(b)))
        result[mode]=dict(summary=summary,digest=digest(rows),changed=sorted(k for k in rows if rows[k]!=before[k]))
    agent=C["I"]["X"]["F"]["load"](str(path))
    carts={}
    for policy,fee,rule in product((False,True),(0,93),("standard","pay")):
        x,y=[C["exercise"](agent,policy,hidden,fee,rule) for hidden in (False,True)]
        carts[f"{int(policy)}/{fee}/{rule}"]=dict(full=x,delta=y)
    assert json.loads(json.dumps(carts))==read(P,"cart")
    result["cart"]=dict(cases=16,digest=digest(carts))
    prev=read(B,"early")
    actual=Ear["run"](path)
    assert actual==prev["u58"]["changes"]|prev["gfmj"]["changes"]
    result["early"]=dict(cases=len(actual),digest=digest(actual))
    data=H["main"](root,arm)
    assert data["digests"]==read(B,"contacts")["digests"]
    result["contacts"]=data
    return result


def work(job):
    root,shop=job
    path=root/"arms/bfp.py"
    assert B["sha256"](path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["bfp"]["sha256"]
    if shop in ("bakery","ceramics"):
        rows=B["execute"]((path,False)) if shop=="bakery" else C["work"]((root,"bfp",False))[1]
        baseline=read(shop)["u60"]["changes"]
        result=read("final")[shop]["against_v60"]
        assert rows==baseline|result["changes"] and H(rows)==result["digest"]
        return shop,dict(cases=len(rows),digest=H(rows),summary=result["by"]["total"])
    if shop=="bills":
        baseline=read("bills")["u60"]
        rows=Bill["run"](root,"bfp")
        assert rows==baseline["changes"] and H(rows)==baseline["digest"]
        return shop,dict(cases=len(rows),digest=H(rows),summary=baseline["summary"])
    if shop=="reserve":
        base=read("reserve")["u60"]["changes"]
        play=Bill["fixture"]()
        pair=B["L"]["load"](str(path))
        rows={}
        for key in base:
            steps,label,bill=key.split("/")
            row=play(pair,1,int(steps),"solo",label,bill)
            issued=[i for i,a in enumerate(row["actions"],1) if a[0]=="message_customer" and a[1]["text"]==B["QUESTION"]]
            rows[key]=dict(row=row,remaining=int(steps)-issued[-1] if issued else None)
        assert rows==base
        return shop,dict(cases=len(rows),digest=H(rows))
    earlier=read("final")[shop]
    if shop=="continuity":
        for arm in ("u65","ny","bfp"):
            target=root/"arms"/(arm+".py")
            expected=dict(earlier,contacts=dict(earlier["contacts"],sha256=B["sha256"](target.read_bytes()).hexdigest()))
            if arm!="bfp":
                assert E["work"]((root,arm,shop))[1]==expected
                continue
            rows=continuity(root,arm)
            for k in ("contacts","early","cart"):assert rows[k]==expected[k]
        return shop,rows
    arm,rows=E["work"]((root,"bfp",shop))
    assert H(rows)==earlier["digest"] and len(rows)==earlier["cases"],shop
    return shop,earlier


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={}
    with ProcessPoolExecutor(3) as pool:
        for shop,data in pool.map(work,[(root,s) for s in SHOPS]):
            out[shop]=data
            print(shop,"matched",file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
