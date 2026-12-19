"""Rerun the revised scope against all stores, previous controls and the labelled state grid."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
D=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(D/(k+"-Codex.py")))
S,C,G=map(load,("stores","ceramics","boundaries"))
B=C["B"]
H=B["H"]
PIN="8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55"
SHOPS="bakery ceramics art limits confirm outdoor continuity boundaries".split()


def work(job):
    root,shop=job
    path=root/"arms/wce.py"
    assert sha256(path.read_bytes()).hexdigest()==PIN
    ref=lambda name:json.loads((root/(name+".json")).read_bytes())
    if shop in ("bakery","ceramics"):
        run=(lambda reverse:B["execute"]((path,reverse))) if shop=="bakery" else (lambda reverse:C["work"]((root,"wce",reverse))[1])
        rows=run(False)
        assert rows==run(True)
        baseline=ref(shop)
        base=baseline["u60"]["changes"]
        result=B["compare"](base,rows)
        enhanced=base|baseline["sce"]["changes"]
        changes=B["compare"](enhanced,rows)
        assert set(result["flags"])=={"gain"} and not set(changes["flags"])-{"gain"}
        assert set(result["changes"])==set(baseline["wide"]["changes"])|set(baseline["ce"]["changes"])
        assert all(rows[k]==v for alt in ("ce","wide") for k,v in baseline[alt]["changes"].items())
        return shop,dict(against_v60=result,against_sce=changes)
    if shop=="boundaries":
        rows=G["run"](root,"wce")
        base=G["run"](root,"u60")
        assert H(base)==ref("boundaries")["u60"]["digest"]
        delta={k:v for k,v in rows.items() if v!=base[k]}
        expected=ref("boundaries")
        assert delta==expected["wide"]["changes"]|expected["ce"]["changes"]
        assert all((rows[k]!=base[k])==(G["expected"](k,"wide") or G["expected"](k,"ce")) for k in rows)
        return shop,dict(cases=len(rows)*len(G["REPLIES"]),delta=delta,digest=H(rows),
                         changed=sum(v!=x for k in rows for v,x in zip(rows[k],base[k])))
    arm,rows=S["work"]((root,"wce",shop))
    if shop=="continuity":
        old=S["read"](shop)["ne"]
        assert rows==dict(old,contacts=dict(old["contacts"],sha256=PIN))
        return shop,rows
    earlier=S["read"](shop)["ne"]
    assert H(rows)==earlier["digest"],shop
    return shop,dict(digest=H(rows),cases=len(rows),summary=earlier["by"]["total"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={}
    with ProcessPoolExecutor(4) as pool:
        for shop,data in pool.map(work,[(root,s) for s in SHOPS]):
            out[shop]=data
            print(shop,str(data.get("against_v60",{}).get("by",{}).get("total","matched")),file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
