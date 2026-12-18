"""Repeat the final-contact and automatic retry suites against frozen observations."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v43-plan"
T=HERE.parent/"v43-build"
R=runpy.run_path(str(OLD/"fresh-Codex.py"))
C=runpy.run_path(str(T/"channel-Codex.py"))
load=lambda file:json.loads(file.read_bytes())


def main(root,pins):
    retry,channel={},{}
    old=load(OLD/"fresh-Codex.json")["retry"]
    last=load(T/"channel-Codex.json")["arms"]
    for k in ("u43","room","n","cq","ncq"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        seq,hist=R["retry"](path)
        rows=C["run"](path)
        if k=="u43":
            before,base=rows,hist
            assert hist=={**old["u42"]["rows"],**old["acw"]["rows"]}
            assert rows=={**last["u42"]["rows"],**last["acw"]["rows"]}
        retry[k]=dict(clean=sum(v["correct"] for v in hist.values()),
          contacts=sum(len(v["messages"]) for v in hist.values()),
          orders=sum(v["approved"] and bool(v["charged"]) for v in hist.values()),
          wrong=[i for i,v in hist.items() if not v["correct"]],
          changed_clean=[i for i,v in hist.items() if base[i]["correct"] and base[i]!=v],
          rows={i:v for i,v in hist.items() if hist is base or v!=base[i]})
        channel[k]=C["summarize"](rows,before)
    return dict(retry=retry,channel=channel,inputs=seq,actors=C["TURNS"],goods=C["GOODS"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),load(Path(sys.argv[2]))),sort_keys=True))
