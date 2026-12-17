"""Explicitly exercise name-filtered suites and the three frozen cancellation runners."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE.parent/(k+"-Codex.py")))
C,D,P=(load("v29-build/cancel"+suffix) for suffix in ("","-cycle","-pair"))
L=load("v29-review/loops")
Q=load("v29-review/compare")
digest=lambda rows:sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()


def measure(path):
    text=path.read_text()
    groups=dict(cancellation=C["replay"](text),cycle=D["replay"](text),
                delayed=D["replay"](text,D["delayed"]()),pairs=P["replay"](text))
    agent=L["F"]["load"](str(path))
    for retry in (False,True):
        groups["retry" if retry else "loop"]={
            f"{q}/{label}/{int(stop)}": L["episode"](agent,q,label,stop,retry)
            for q,label,stop in product(L["QUESTIONS"],L["REPLIES"],(False,True))}
    groups["mixed"]=Q["E"]["interactions"](path)
    K=Q["K"]
    agent=K["F"]["load"](str(path))
    groups["compound"]={k:K["measure"](agent,*r) for k,*r in K["cases"]()}
    return groups


def main(root,manifest):
    pins=json.loads(manifest.read_bytes())["trials"]
    out={}
    for name in ("base","ac"):
        path=root/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[name]["sha256"]
        rows=measure(path)
        if name=="base":base=rows
        correct=lambda r:r.get("correct",r.get("ok"))
        assert all(type(correct(r))==bool for group in rows.values() for r in group.values())
        assert rows.keys()==base.keys()
        for k,group in rows.items():
            assert group.keys()==base[k].keys()
            delta={i for i,r in group.items() if r!=base[k][i]}
            target={"ordinary preparation/direct","ordinary preparation/finish"} if k=="cancellation" and name=="ac" else set()
            assert delta==target
            for i in delta:
                old,new=base[k][i],group[i]
                assert not correct(old) and correct(new) and old["charged"]==1100 and new["charged"]==0
                assert new["calls"]==old["calls"][:-1]+["end_without_buying"] and old["calls"][-1]=="checkout 1100"
        out[name]={k:dict(cases=len(group),signature=digest(group),
             changed={i:[base[k][i],r] for i,r in group.items() if r!=base[k][i]},
             failed=[i for i,r in group.items() if not correct(r)]) for k,group in rows.items()}
    return dict(pins={k:pins[k]["sha256"] for k in out},arms=out)


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
