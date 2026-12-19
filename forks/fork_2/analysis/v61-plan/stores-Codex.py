"""Recheck immutable store oracles. Keep per-input changes, requests, actions and receipts."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
P=A/"v60-plan"
lib=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
read=lambda k,base=P:json.loads((base/(k+"-Codex.json")).read_bytes())
S=lib("art")
I,E=S["I"],S["E"]
L,C,T=map(lib,("limits","confirm","continuity"))


def work(job):
    root,arm,shop=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    if shop=="limits":return arm,L["run"](root,arm)
    if shop=="confirm":return C["run"]((root,arm,False))
    if shop=="continuity":return arm,T["check"](root,arm)
    return arm,(E if shop=="outdoor" else I)["run"](path)


def main(root):
    data={}
    with ProcessPoolExecutor(4) as pool:
        for shop in ("limits","confirm","art","outdoor","continuity"):
            arms=["u60","sce"] if shop in ("outdoor","continuity") else ["u60","q","qr","risk","sce"]
            reference=read(shop)
            out=data[shop]={}
            for arm,rows in pool.map(work,[(root,k,shop) for k in arms]):
                if shop=="continuity":
                    old=reference["ne"]
                    assert rows==dict(old,contacts=dict(old["contacts"],sha256=rows["contacts"]["sha256"]))
                    out[arm]=rows
                    continue
                if arm=="u60":
                    base=rows
                    assert I["H"](base)==reference["ne"]["digest"]
                result=I["compare"](base,rows) if shop!="outdoor" else E["compare"](rows,base)
                if arm=="sce":assert not result["changes"]
                out[arm]=result
                print(shop,arm,result["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
