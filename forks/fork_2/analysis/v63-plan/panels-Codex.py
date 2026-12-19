"""Run the same final trial against every previous v62 shop with immutable baselines."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
P=A/"v62-plan"
C=A/"v62-build"
L=runpy.run_path(str(P/"loomshop-Codex.py"))
H=runpy.run_path(str(C/"hardware-Codex.py"))
Z=runpy.run_path(str(C/"horizons-Codex.py"))
B=L["B"]
SHOPS=("sewing","hardware","horizons","plain","strict")


def rows(job):
    root,shop,arm,reverse=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    if shop=="hardware":data=H["execute"]((path,reverse))
    elif shop=="horizons":data=Z["work"]((root,arm,reverse))[1]
    else:data=L["work"]((root,arm,shop,reverse))[1]
    return shop,arm,data


def main(root):
    reports={}
    with ProcessPoolExecutor(4) as pool:
        for shop,arm,data in pool.map(rows,[(root,s,k,r) for s in SHOPS for k,r in (("scope",False),("scope",True),("block",False),("nm",False),("expanded",False),("strict",False))]):
            base=C if shop in ("hardware","horizons") else P
            source=json.loads((base/(shop+"-Codex.json")).read_bytes())
            original=source["u61"]["changes"]|source["am"]["changes"]
            assert B["H"](original)==source["am"]["digest"] and set(original)==set(data)
            if arm in reports.setdefault(shop,{}):
                assert data==original|reports[shop][arm]["changes"]
                continue
            r=B["compare"](original,data)
            reports[shop][arm]=r
            print(shop,arm,r["by"]["total"],file=sys.stderr,flush=True)
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
