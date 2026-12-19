"""Repeat product, measurement and question trials on the frozen source and decision candidate."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
A=Path("forks/fork_2/analysis")
P=A/"v53-plan"
Q=runpy.run_path(str(P/"questions-Codex.py"))
D=runpy.run_path(str(P/"dimensions-Codex.py"))
S=runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))
read=lambda parent,key:json.loads((parent/(key+"-Codex.json")).read_bytes())
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def one(job):
    root,arm=job
    agent=S["load"](root,arm)
    info={}
    for task in ("products","dimensions","questions"):
        if task=="products":
            before=read(A/"v52-plan",task)["cases"]
            rows=D["P"]["run"](agent,"normal")
        if task=="dimensions":
            ref=read(P,task)["changed"]
            before=ref["u52"]|ref["as"]
            rows={w+"/"+case:D["exercise"](agent,w,case) for w,case in product(D["P"]["WORLDS"],D["CASES"])}
        if task=="questions":
            before=read(P,task)["rows"]
            rows={f"{w}/{d}/{s}/{g}/{p}/{style}":Q["exercise"](agent,w,d,s,g,p,style)
                  for w,d,s,g,p,style in product(Q["S"]["WORLDS"],("none","notice","approval","both"),(0,1),
                  Q["GOALS"],Q["MODES"],("responsive","first","last","single"))}
        assert H(before)==H(rows),task
        info[task]=dict(cases=len(rows),digest=H(rows))
        print(arm,task,len(rows),file=sys.stderr,flush=True)
    return info


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    jobs=[(Path(sys.argv[1]),arm) for arm in ("u53","pf")]
    with ProcessPoolExecutor(2) as pool:
        result={arm:record for (_,arm),record in zip(jobs,pool.map(one,jobs),strict=True)}
    assert result["u53"]==result["pf"]
    print(json.dumps(result,sort_keys=True))
