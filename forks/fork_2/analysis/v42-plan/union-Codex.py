"""Compare identical states even where the previous runner derives seeds from source bytes."""
from pathlib import Path
from hashlib import sha256
import runpy,subprocess,sys,json

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE.parent/"v28-build/preservation-Codex.py"))
load=lambda file:json.loads(file.read_bytes())


def compare(root,manifest,paired,paid):
    pins=load(manifest)["trials"]
    records={"u41":load(HERE.parent/"v41-plan/paired-Codex.json"),"svp":load(paired)}
    seeds=sorted(set().union(*(v["seeds"] for v in records.values())))
    assert len(seeds)>=max(len(v["seeds"]) for v in records.values())
    result={}
    for n,r in records.items():
        path=root/(n+".py")
        assert sha256(path.read_bytes()).hexdigest()==r["prior"]["tested"]==pins[n]["sha256"]
        runner=P["OLD"]/"variants-Codex.py"
        variants=json.loads(subprocess.check_output([sys.executable,"-IB",runner,path,paid]))
        for i,info in enumerate(P["G"]["STATES"]):
            rows=P["P"]["play"](path,paid,info,i,variants,seeds)
            assert result.setdefault(info[0],rows)==rows
            for old in records.values():
                subset=[row for row in rows if row[0] in old["seeds"]]
                assert P["digest"](subset)==old["paired"][info[0]]["sha256"]
    return dict(seeds=seeds,paired={k:dict(equal=len(v),digest=P["digest"](v)) for k,v in result.items()})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(*(Path(s).resolve() for s in sys.argv[1:])),indent=1))
