"""Reduce unchanged historical outputs only after comparing their per-panel records with v51."""
from pathlib import Path
from collections import Counter
import json, sys

T=Path("forks/fork_2/analysis/v51-plan")
old=lambda name:json.loads((T/(name+"-Codex.json")).read_bytes())


def check(root):
    data=lambda name:json.loads((root/(name+".json")).read_bytes())
    pins=data("sources")["trials"]
    m=data("matrix")
    assert m["cases"]==old("matrix")["cases"]==4156
    assert m["arms"].keys()==pins.keys()
    for k,item in m["arms"].items():
        oracle=old("matrix")["arms"]["base" if k=="base" else "ab"]
        assert item==dict(oracle,sha256=pins[k]["sha256"])
    assert data("preserve")["arms"]["ab"]["groups"]==old("preserve")["arms"]["ab"]["groups"]
    count=sum(v["cases"] for v in data("preserve")["arms"]["ab"]["groups"].values())
    assert count==1318
    groups={}
    for name in ("grants","unseen","reserve","endpoints","interaction"):
        rows=data(name)["arms"]
        actual={}
        for arm in set(rows)&set(pins)-{"base"}:
            def stable(x):return {k:r for k,r in x.items() if k!="sha256"}
            assert stable(rows[arm])==stable(old(name)["arms"]["ab"]),(name,arm)
            actual[arm]=True
        assert actual["ab"]
        groups[name]=actual
    assert data("transfer")==dict(old("transfer"),candidate=pins["ab"]["sha256"])
    accumulated=Counter()
    replays={}
    for name in ("grid","past"):
        for k,r in data(name)["results"].items():
            ref=old(name)["results"][k]
            assert r["totals"]["ab"]==r["totals"]["control"]==ref["totals"]["ab"]
            assert r["groups"].keys()==ref["groups"].keys() and r["exceptions"]==ref["exceptions"]
            for g,v in r["groups"].items():assert v["ab"]==v["control"]==ref["groups"][g]["ab"]
            accumulated.update({i:r["totals"]["ab"][i] for i in ("cases","complete","wins","changed")})
            replays[k]=r["totals"]["ab"]
    assert accumulated==dict(cases=370,complete=362,wins=252,changed=0)
    return dict(matrix=dict(cases=m["cases"],per_trial={k:v["passed"] for k,v in m["arms"].items()}),
                preserved=count,panels=groups,transfer=data("transfer"),archive=replays,total=accumulated)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
