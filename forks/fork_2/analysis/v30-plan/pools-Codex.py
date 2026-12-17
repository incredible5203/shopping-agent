"""Identify the first rejecting test per listing during actual fallback basket construction."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import runpy,json,sys

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/"choice-proof-Codex.py"))
H,R,A=G["H"],G["R"],G["A"]
R["PLAN"]["HISTORY"]=G["READ"](H["OLD"]/"results-Codex.json")["cells"]


def group(job):
    archive,name,offset,parts=job
    for i,(path,ep,disk,calls) in enumerate(R["records"]("v29",archive,name)):
        if i%parts!=offset:continue
        assert A["sha"](path)==H["C"]["PIN"]
        expect=H["EXPECTED"][name,ep["task"]]
        reviews=[]
        def capture(frame,verdict):
            f=frame.f_locals
            a,cache=f["self"],f.get("cache") or {}
            reasons=[{k:r[k] for k in ("source","state","line","requirement") if k in r}
                     for r in cache.get("current",[])]
            reviews.append(dict(step=a.step,revision=a.cart_at,lines=sorted(f["ids"]),
                objective=a.pick_mode,exit=frame.f_lineno,verdict=verdict,
                cached=bool(cache),reasons=reasons,proposals=len(cache.get("proposed",[]))))
        calls.sort(key=lambda c:c["call"])
        checks=G["profile_one"](ep,disk,calls,expect,"proven_basket",capture)
        yield dict(cell=name,task=ep["task"],credit=expect["credited"],pools=checks,
                   reviews=reviews)


def collect(job):
    return list(group(job))


def main(root):
    jobs=[(root,n,i,p) for n in A["CELLS"] for p in (4 if n in ("smoke-single","AE") else 2,) for i in range(p)]
    with ProcessPoolExecutor(4) as pool:
        rows=sorted((r for results in pool.map(collect,jobs) for r in results),key=lambda r:(r["cell"],r["task"]))
    assert len(rows)==74 and {(r["cell"],r["task"]) for r in rows}==H["EXPECTED"].keys()
    return dict(control=H["C"]["PIN"],episodes=rows)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
