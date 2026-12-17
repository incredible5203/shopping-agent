"""Run request_scope on archived original requests with their corresponding parsed items."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE.parent/"v28-build/exposure-Codex.py"))
F=X["D"]["F"]
PINS=json.loads((HERE/"source-Codex.json").read_bytes())["trials"]


def test(path):
    assert sha256(path.read_bytes()).hexdigest()==PINS[path.stem]["sha256"]
    return F["load"](str(path))


def scope(agent,request,brief):
    store=F["Store"](F["LIB"]["CARDS"],replies=[])
    ep=F["episode"](*agent,store,[],steps=24)
    ep.request=request
    ep.items=[]
    ep.items_of_brief(deepcopy(brief))
    status=ep.request_scope()
    assert not store.calls and not ep.cost
    return status,getattr(ep,"charge_cap",None),len(ep.items)


def main(work,roots):
    agents={k:test(work/(k+".py")) for k in ("base","scr","t")}
    results={}
    for version,root in zip(X["VERSIONS"],roots,strict=True):
        assert version in root.parent.name
        by_cell={}
        for cell in sorted(X["CELLS"]):
            folder=root/(cell+"-"+version+"-s0")
            pin=X["CELLS"][cell][version]
            for name,digest in pin["records_sha256"].items():
                assert sha256((folder/name).read_bytes()).hexdigest()==digest
            original,briefs={},{}
            with (folder/"calls.jsonl").open() as stream:
                for line in stream:
                    r=json.loads(line)
                    prompt=r["request"]["messages"][0]["content"]
                    if not isinstance(prompt,str):continue
                    if prompt.startswith("Read the shopper's request below. List the steps"):
                        original[r["episode"]]=prompt.split("\n\nREQUEST:\n",1)[1]
                    if prompt.startswith("You prepare a shopping task"):
                        assert r["episode"] not in briefs
                        briefs[r["episode"]]=X["parse"](r)
            episodes=[json.loads(line) for line in (folder/"episodes.jsonl").read_text().splitlines()]
            assert len(episodes)==len(briefs)==len(original)==pin["episodes"]
            counts=Counter(cases=0,wins=0,misses=0,base_active=0,scr_active=0,t_active=0,conditional_amount=0)
            for record in episodes:
                eid=record["episode"]
                win=record["verdict"]["correct"]
                counts.update(cases=1,wins=int(win),misses=int(not win))
                for label,agent in agents.items():
                    state,amount,size=scope(agent,original[eid],briefs[eid])
                    counts[label+"_active"]+=int(bool(state))
                    counts["conditional_amount"]+=int(amount is not None)
                    assert size
            by_cell[cell]=counts
        results[version]=by_cell
    sums=Counter()
    for data in results.values():
        for row in data.values():sums.update(row)
    assert sums["cases"]==296 and sums["wins"]==201
    return dict(pins={k:PINS[k]["sha256"] for k in agents},totals=sums,by_cell=results,
                method="Offline classification of initial requests only. No raw customer text, inferred verdicts or simulated purchases.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),list(map(Path,sys.argv[2:]))),indent=2))
