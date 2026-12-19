"""Compare every decision report against its pinned predecessor, allowing program identity only."""
from pathlib import Path
from hashlib import sha256
import sys,json
P=Path("forks/fork_2/analysis/v66-plan")
D=Path(__file__).resolve().parent
read=lambda k,base=P:json.loads((base/(k+"-Codex.json")).read_bytes())
NAMES="stores audio authority conditions sequences changes fittings boundaries trace residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def histories(folder):
    assert json.loads((folder/"sources.json").read_bytes())==read("sources",D)
    trials=read("sources",D)["trials"]
    for arm,info in trials.items():
        assert sha256((folder/"arms"/(arm+".py")).read_bytes()).hexdigest()==info["sha256"]
    prior=read("sources")["trials"]["cny"]
    selected=trials["cny"]
    def replace(x):
        if isinstance(x,dict):return {k:replace(v) for k,v in x.items()}
        if isinstance(x,list):return [replace(v) for v in x]
        return prior["sha256"] if x==selected["sha256"] else x
    for name in NAMES:
        current=json.loads((folder/(name+".json")).read_bytes())
        if name=="preserve":
            assert current["arms"]["cny"]["pin"]==selected
            current["arms"]["cny"]["pin"]=prior
        assert replace(current)==read(name),name
    return dict(names=NAMES,reports=len(NAMES),sha256=selected["sha256"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(histories(Path(sys.argv[1])),sort_keys=True))
