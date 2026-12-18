"""Reproduce the previous store histories and compare all actions, limits and changed paths."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import json,sys,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
P=runpy.run_path(str(OLD/"panels-Codex.py"))
env=P["run"].__globals__
read=P["read"]


def run(path):
    return P["run"](path)


def execute(root,pins,names):
    result={}
    for n in names:
        env.update(panel=n,task=P["setup"](n))
        prior=read(OLD/(P["files"][n]+"-Codex.json"))[n]["arms"]["rcg"]
        keys=["u45",pins["selected"]]
        paths=[root/(key+".py") for key in keys]
        for k,path in zip(keys,paths):
            assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        with ProcessPoolExecutor(2) as pool:
            a,b=pool.map(run,paths)
        stats=P["stats"]
        summary=stats(a)
        assert summary=={k:prior[k] for k in summary},n
        delta=P["compare"](a,b)
        def totals(rows):
            return [round(sum(P["counts"](v)[j] for v in rows.values()),7) for j in range(3)]
        assert totals(a)==prior["totals"]
        result[n]=dict(before=summary,after=stats(b),delta=delta,resources=[totals(a),totals(b)],
                       changed={i:[a[i],v] for i,v in b.items() if a[i]!=v})
        print(n,summary["clean"],stats(b)["clean"],len(result[n]["changed"]),file=sys.stderr,flush=True)
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(execute(Path(sys.argv[1]),read(Path(sys.argv[2])),sys.argv[3:]),sort_keys=True))
