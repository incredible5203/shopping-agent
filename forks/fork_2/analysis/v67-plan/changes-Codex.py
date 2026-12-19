"""Reapply the earlier offer-change controls on the frozen and selected programs."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json
P=Path("forks/fork_2/analysis/v65-plan")


def run(job):
    root,arm,name=job
    path=P/(name+"-Codex.py")
    source=path.read_text()
    assert source.count('arms/u64.py')==source.count('["u64"]')==1
    g=dict(__file__=str(path),__name__="harness")
    exec(compile(source.replace("arms/u64.py","arms/"+arm+".py").replace('["u64"]','["'+arm+'"]'),str(path),"exec"),g)
    rows=g["run"](root,"control") if name=="fees" else g["work"]((root,"control"))[1]
    prior=json.loads((P/(name+"-Codex.json")).read_bytes())["control"]
    assert rows==prior["changes"]
    return arm+"/"+name,dict(cases=len(rows),digest=prior["digest"],summary=prior["by"]["total"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    with ProcessPoolExecutor(2) as pool:
        out=dict(pool.map(run,[(root,a,n) for a in ("u66","bfp") for n in ("fees","events")]))
    print(json.dumps(out,sort_keys=True))
