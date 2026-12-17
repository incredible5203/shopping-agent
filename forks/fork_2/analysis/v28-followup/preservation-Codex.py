"""Use the v28 five-correction oracle with the independently pinned candidate and no test edits."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-build"
P=runpy.run_path(str(OLD/"preservation-Codex.py"))
G=P["G"]
read=P["read"]


def run(candidate,work,paid):
    manifest=read(HERE/"source-Codex.json")
    pin=sha256(candidate.read_bytes()).hexdigest()
    assert manifest["trials"]["scr"]["sha256"]==pin and manifest["trials"]["scr"]["room"]>=0
    assert P["PINS"]["trials"]["proposed"]==manifest["control"] and P["PINS"]["control"]==manifest["frozen"]
    # Supply the new input digest in memory. Keep the historical oracle and all assertions unchanged.
    P["PINS"]["trials"]["proposed"]=manifest["trials"]["scr"]
    results=P["compare"](candidate,work,paid)
    v28=read(OLD/"preservation-Codex.json")
    assert results["results"]==v28["results"]
    seeds=sorted(set(v28["seeds"]+results["seeds"]))
    assert len(seeds)==36
    paired={}
    for i,info in enumerate(G["STATES"]):
        # Rebuild the fixture descriptors from the original runner for each candidate.
        def variants(path):
            runner=P["OLD"]/"variants-Codex.py"
            raw=P["subprocess"].check_output([sys.executable,"-IB",runner,path,paid])
            return json.loads(raw)
        if i==0:
            baseline=candidate.with_name("base.py")
            assert sha256(baseline.read_bytes()).hexdigest()==v28["tested"]
            v0,v1=variants(baseline),variants(candidate)
        left=P["P"]["play"](baseline,paid,info,i,v0,seeds)
        right=P["P"]["play"](candidate,paid,info,i,v1,seeds)
        assert left==right
        paired[info[0]]=dict(identical=len(left),sha256=P["digest"](left))
    assert sum(x["identical"] for x in paired.values())==792
    return dict(prior=results,working=v28["tested"],seeds=seeds,paired=paired)


if __name__=="__main__":
    print(json.dumps(run(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
