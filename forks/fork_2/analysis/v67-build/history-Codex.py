"""Compare every decision report against its pinned predecessor, allowing program identity only."""
from pathlib import Path
from hashlib import sha256
import sys,json
P=Path("forks/fork_2/analysis/v67-plan")
D=Path(__file__).resolve().parent
read=lambda k,base=P:json.loads((base/(k+"-Codex.json")).read_bytes())
NAMES="stores kitchen rights questions fittings changes boundaries trace exceptions residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def histories(folder):
    assert json.loads((folder/"sources.json").read_bytes())==read("sources",D)
    trials=read("sources",D)["trials"]
    for arm,info in trials.items():
        assert sha256((folder/"arms"/(arm+".py")).read_bytes()).hexdigest()==info["sha256"]
    assert read("sources")==read("sources",D)
    assert json.loads((folder/"layout.json").read_bytes())==read("layout")
    selected=trials["bfp"]
    for name in NAMES:
        current=json.loads((folder/(name+".json")).read_bytes())
        assert current==read(name),name
    return dict(names=NAMES,reports=len(NAMES),sha256=selected["sha256"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(histories(Path(sys.argv[1])),sort_keys=True))
