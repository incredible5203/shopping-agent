"""Run the original scripted store through both complete entry points."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/"v29-review"
FORK=HERE.parents[1]
L=runpy.run_path(str(REVIEW/"loops-Codex.py"))


def run():
    trials=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]
    tested={}
    for name,file in (("base","agent_v28.py"),("narrow","dist/agent.py")):
        path=FORK/file
        pin=sha256(path.read_bytes()).hexdigest()
        assert pin==trials[name]["sha256"]
        agent=L["F"]["load"](str(path))
        tested[name]=dict(sha256=pin)
        for scenario in ("loops","retry"):
            expected=json.loads((REVIEW/(scenario+"-Codex.json")).read_bytes())["arms"][name]["rows"]
            rows={f"{q}/{label}/{int(stop)}":L["episode"](agent,q,label,stop,scenario=="retry")
                  for q,label,stop in product(L["QUESTIONS"],L["REPLIES"],(False,True))}
            assert rows==expected,(name,scenario,[k for k in rows if rows[k]!=expected[k]])
            tested[name][scenario]=dict(cases=len(rows),passed=sum(r["correct"] for r in rows.values()),
                purchases=sum(r["status"]=="bought" for r in rows.values()),
                store_calls=sum(r["steps"] for r in rows.values()),model_calls=sum(len(r["model"]) for r in rows.values()),
                identical_to_review=True)
        assert sha256(path.read_bytes()).hexdigest()==pin
    return tested


if __name__=="__main__":
    print(json.dumps(run(),indent=1))
