"""Confirm the unchanged budget and interview gaps after revising the question guard."""
from hashlib import sha256
from pathlib import Path
import runpy,json,sys
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"basket-limit-Codex.py"))
S=B["S"]


def run(root):
    read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())
    control=read("basket-limit")
    pins=read("sources")["trials"]
    records={}
    for n in ("base","dto","dtos"):
        path=root/(n+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[n]["sha256"]
        agent=B["F"]["load"](str(path))
        observed={("direct" if direct else "finish")+" / "+case:B["probe"](agent,case,direct)
                     for case in B["CASES"] for direct in (True,False)}
        current={("direct" if direct else "finish")+" / "+case:S["scenario"](agent,case,direct)
                    for case in S["PREFERENCES"] for direct in (True,False)}
        assert json.loads(json.dumps(observed))==control["base"]["rows"]==control["dtos"]["rows"]
        if n=="base":prior=current
        assert prior==current
        records[n]=dict(sha256=pins[n]["sha256"],limits=len(observed),limit_passed=sum(r["correct"] for r in observed.values()),
           over_limit=sum(r["unauthorized"] for r in observed.values()),interview=len(current),
           interview_passed=sum(r["correct"] for r in current.values()),
           overcharge={k:r["cents"] for k,r in current.items() if "lower budget" in k},
           observed=sha256(json.dumps(observed,sort_keys=True).encode()).hexdigest(),
           current=sha256(json.dumps(current,sort_keys=True).encode()).hexdigest())
    return records


if __name__=="__main__":
    assert __debug__
    print(json.dumps(run(Path(sys.argv[1])),indent=1))
