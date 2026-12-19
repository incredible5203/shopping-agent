"""Recheck price and stock changes, compatibility probes and the earlier v61 study."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,gc
from functools import lru_cache
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
P=Path("forks/fork_2/analysis/v68-plan")
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())
def main(root,arm):
    target=root/"arms"/(arm+".py")
    pin=sha256(target.read_bytes()).hexdigest()
    assert pin==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    changes=runpy.run_path(str(P/"changes-Codex.py"))
    out={}
    for name in ("fees","events"):
        row=changes["run"]((root,arm,name))[1]
        assert row==read("changes")["qd/"+name]
        out[name]=row
        print(name,"matched",file=sys.stderr,flush=True)
    file=P/"fittings-Codex.py"
    ctx=dict(__file__=str(file),__name__="harness")
    original=file.read_text()
    assert original.count("u67")==2
    exec(compile(original.replace("u67",arm),str(file),"exec"),ctx)
    report=read("fittings")
    for mode in ("control","links","equal","joint"):
        _,rows,events=ctx["run"]((root,mode))
        assert rows==report["control"]["record"]["changes"]|report[mode]["record"]["changes"]
        assert json.loads(json.dumps(events))==report[mode]["trace"]
        out[mode]=dict(cases=len(rows),digest=report[mode]["record"]["digest"],summary=report[mode]["record"]["by"]["total"])
    print("fittings matched",file=sys.stderr,flush=True)
    file=P/"earlier-Codex.py"
    ctx=dict(__file__=str(file),__name__="harness")
    src=file.read_text().replace('("u65","ny","qd")','("qd",)').replace('qd',arm)
    exec(compile(src,str(file),"exec"),ctx)
    prior=read("previous")
    prior["continuity"]["contacts"]["sha256"]=pin
    for name in ctx["SHOPS"]:
        row=ctx["work"]((root,name))[1]
        assert json.loads(json.dumps(row))==prior[name],name
        out[name]=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
        print(name,"matched",file=sys.stderr,flush=True)
        gc.collect()
    return out
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
