"""Keep each earlier oracle and the first divergent point. Summarize only after full comparison."""
from collections import Counter
import json,sys
from pathlib import Path
A=Path("forks/fork_2/analysis")
old=lambda name:json.loads((A/"v51-plan"/(name+"-Codex.json")).read_bytes())
prior=lambda name:json.loads((A/"v52-plan"/(name+"-Codex.json")).read_bytes())


def check(root):
    read=lambda key:json.loads((root/(key+".json")).read_bytes())
    pins=read("sources")["trials"]
    m=read("matrix")
    assert set(m["arms"])=={"base","u52","room","a","s","as"} and m["cases"]==4156
    anchor=old("matrix")["arms"]
    for k,outcome in m["arms"].items():
        assert outcome==dict(anchor["base" if k=="base" else "ab"],sha256=pins[k]["sha256"])
    groups=read("preserve")["arms"]["as"]["groups"]
    assert groups==old("preserve")["arms"]["ab"]["groups"]
    kept=sum(v["cases"] for v in groups.values())
    assert kept==1318
    replays=read("replay")["results"]
    assert replays.keys()==prior("regression")["archive"].keys()
    totals=Counter()
    for name,row in replays.items():
        ref=old("grid" if name=="v29" else "past")["results"][name]
        assert row["totals"]["as"]==row["totals"]["control"]==prior("regression")["archive"][name]
        assert row["exceptions"]==ref["exceptions"] and row["groups"].keys()==ref["groups"].keys()
        for k,r in row["groups"].items():assert r["as"]==r["control"]==ref["groups"][k]["ab"]
        totals.update({k:row["totals"]["as"][k] for k in ("cases","complete","changed","wins")})
    assert totals==dict(cases=370,complete=362,changed=0,wins=252)
    retained=read("retained")
    assert retained==dict(prior("controls"),arms=["as"])
    return dict(matrix={k:v["passed"] for k,v in m["arms"].items()},cases=m["cases"],preserved=kept,
                replays=totals,versions={k:v["totals"]["as"] for k,v in replays.items()},
                studies=retained["studies"],selected=pins["as"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
