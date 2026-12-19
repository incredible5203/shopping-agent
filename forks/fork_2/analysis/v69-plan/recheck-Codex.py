"""Confirm all prior deltas against direct store outputs without any intermediate overlay."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
D=Path(__file__).parent
S=runpy.run_path(str(D/"stores-Codex.py"))
V=S["S"]["S"]
BASE=S["B"]
def run(job):
    root,shop,arm=job
    raw={"lighting":V["L"]["run"],"audio":V["X"]["work"],"irrigation":V["I"]["run"]}[shop]((root,arm,False))[1]
    result=BASE["compare"](S["original"](shop),raw)
    assert result["digest"]==BASE["H"](raw)
    return shop,arm,result
if __name__=="__main__":
    root=Path(sys.argv[1])
    prior=json.loads((S["P"].parent/"v67-plan/stores-Codex.json").read_bytes())["shops"]
    changed={k for k,v in prior.items() if v["bfp"]["changes"]}
    assert changed=={"audio","lighting","irrigation"}
    jobs=[(root,s,a) for s in sorted(changed) for a in ["layout","htcsxv","htcbyn"]+(["s","x","v","sxv"] if s=="audio" else [])]
    out={}
    with ProcessPoolExecutor(2) as pool:
        for shop,arm,r in pool.map(run,jobs):
            out.setdefault(shop,{})[arm]=r
            print(shop,arm,r["by"]["total"],file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
