"""Preserve original buyer codes, real approvals, relay handling and older rights decisions."""
from pathlib import Path
import runpy,sys,json
from concurrent.futures import ProcessPoolExecutor
P=Path("forks/fork_2/analysis/v69-plan")
Q=P.parent/"v68-plan"
lib=lambda n,d=P:runpy.run_path(str(d/(n+"-Codex.py")))
read=lambda n,d=P:json.loads((d/(n+"-Codex.json")).read_bytes())
def work(job):
    root,arm,k=job
    if k=="dialogue":
        ctrl=read("rights")["htcbyn"]
        R=lib("rights",Q)
        db=R["work"]((root,arm))[1]
        base=R["work"]((root,"u69"))[1]
        report={}
        for name,rows in base.items():
            assert R["R"]["compare"](rows,rows)["digest"]==ctrl[name]["digest"]
            report[name]=R["R"]["compare"](db[name],rows)
        return k,report
    if k=="senders":
        original=read("senders",Q)|read("panels")["senders"]["main"]["htcbyn"]["changes"]
        rows=lib("senders",Q)["run"](root,arm)
        assert original==rows
        return k,lib("panels")["compare"](original,rows)
    hist=read(k)
    base=hist["u68"]["changes"]|hist["htcbyn"]["changes"]
    mod=lib(k)
    rows=mod["run"](root,arm)
    return k,mod["Y"]["B"]["compare"](base,rows)
if __name__=="__main__":
    root,arm=Path(sys.argv[1]),sys.argv[2]
    with ProcessPoolExecutor(3) as pool:
        out=dict(pool.map(work,[(root,arm,k) for k in ("dialogue","words","variants","senders")]))
    print(json.dumps(out,sort_keys=True))
