"""Compare complete v64 trial histories by key with the exact selected v61 baseline."""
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


def work(job):
    root,shop=job
    path=root/"arms/ack64.py"
    assert B["sha256"](path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["ack64"]["sha256"]
    if shop in ("bakery","ceramics"):
        rows=B["execute"]((path,False)) if shop=="bakery" else C["work"]((root,"ack64",False))[1]
        baseline=read(shop)["u60"]["changes"]
        result=read("final")[shop]["against_v60"]
        assert rows==baseline|result["changes"] and H(rows)==result["digest"]
        return shop,dict(cases=len(rows),digest=H(rows),summary=result["by"]["total"])
    if shop=="bills":
        baseline=read("bills")["u60"]
        rows=Bill["run"](root,"ack64")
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
    arm,rows=E["work"]((root,"ack64",shop))
    earlier=read("final")[shop]
    if shop=="continuity":
        assert rows==dict(earlier,contacts=dict(earlier["contacts"],sha256=B["sha256"](path.read_bytes()).hexdigest()))
        return shop,rows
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
