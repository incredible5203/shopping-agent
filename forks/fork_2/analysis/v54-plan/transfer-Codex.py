"""Independent product names, prices, reused identifiers, sequence, and prior response tests."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import json,sys,runpy
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
S=runpy.run_path(str(HERE/"shops-Codex.py"))
I=runpy.run_path(str(A/"v53-build/independent-Codex.py"))
T=runpy.run_path(str(A/"v53-plan/terms-Codex.py"))
catalog=[("sheet","Sheets",319,dict(material="wool",size="large")),
         ("lamp","Lamps",337,dict(base="iron",shade="cream")),
         ("mug","Mugs",196,dict(volume="400 ml",finish="matte")),
         ("tea towel","Tea towels",405,dict(material="cotton",size="M"))]
original=S["ITEMS"]
other=[(row[0],*entry) for row,entry in zip(original,catalog,strict=True)]
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def old(root,arm):
    directed=json.loads((A/"v53-plan/terms-Codex.json").read_bytes())["changed"]
    fresh=json.loads((A/"v53-build/independent-Codex.json").read_bytes())
    first=I["run"](root/"arms"/(arm+".py"))
    second=T["work"](root,arm)
    assert H(first)==H(fresh["control"]|fresh["changes"])
    assert H(second)==H(directed["u52"]|directed["as"])
    return dict(independent=[len(first),H(first)],terms=[len(second),H(second)])


def main(root):
    jobs=list(product(("new","original"),S["WORLDS"],("open","gift","restart","only_pay","lock","pay"),(0,1)))
    def batch(seq,pair=None):
        out={}
        for family,world,case,full in seq:
            S["play"].__globals__["ITEMS"]=original if family=="original" else other
            result=S["play"](pair or S["load"](root,arm),world,case,full,alt=family=="new")
            out[f"{world}/{family}/{case}/{full}"]=result
        return out
    delta,summary,prior={},{},{}
    for arm in ("u53","pf"):
        rows=batch(jobs)
        interleave=[x for pair in zip(jobs[:60],jobs[60:],strict=True) for x in pair]
        assert rows==batch(jobs,S["load"](root,arm))==batch(reversed(interleave),S["load"](root,arm))
        if arm=="u53":baseline=rows
        summary[arm],diff=S["diff"](baseline,rows)
        delta[arm]=rows if arm=="u53" else diff
        prior[arm]=old(root,arm)
        print(arm,summary[arm]["total"],file=sys.stderr,flush=True)
    return dict(summary=summary,delta=delta,prior=prior)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
