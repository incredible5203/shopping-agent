"""Recheck price interventions on earlier real store paths and explicit revisions."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

A=Path("forks/fork_2/analysis")
P=A/"v57-plan"
load=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
read=lambda k,where=P:json.loads((where/(k+"-Codex.json")).read_bytes())
R=load("rights")
D=load("revisions")
OLD=read("independent",A/"v50-build")["rows"]["v50"]["store"]
PRICE=read("revisions")["normal"]["rows"]


def test(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    out={}
    for mode,measure,baseline in (("dialogue",R["measure"],OLD),("revisions",D["run"],PRICE)):
        rows=measure(path,False)
        assert rows.keys()==baseline.keys()
        # The store returns tuples for some state records. Compare JSON representations.
        rows=json.loads(json.dumps(rows))
        if arm=="u57":assert rows==baseline
        result=R["compare"](rows,baseline)
        lost=[k for k,r in rows.items() if not baseline[k]["errors"] and baseline[k]["public"]["receipt"] and
              baseline[k]["public"]["receipt"]!=r["public"]["receipt"]]
        assert not lost or set(lost)<=set(result["flags"].get("loss",[]))
        out[mode]=result
    return arm,out


def main(root,arms):
    result={}
    with ProcessPoolExecutor(4) as pool:
        for arm,record in pool.map(test,[(root,x) for x in arms]):
            result[arm]=record
            for key,rec in record.items():
                print(arm,key,rec["by"]["total"],{k:len(v) for k,v in rec["flags"].items()},file=sys.stderr,flush=True)
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
