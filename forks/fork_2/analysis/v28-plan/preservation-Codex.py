"""Repeat the v26 runners for frozen v27 and each eligible trial, including both seed sets."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys


HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE.parent/"v27-build/preservation-Codex.py"))
G, V, read, digest = (P[k] for k in ("G","V","read","digest"))
SAVED = read(HERE.parent/"v27-build/preservation-Codex.json")
BASE = HERE.parents[1]/"agent_v27.py"


def measure(source, scratch, paid):
    pin = sha256(source.read_bytes()).hexdigest()
    P["run_checks"](source,scratch,paid)
    reports = {}
    for family in P["CHECKS"]:
        report = read(scratch/(family+".json"))
        if family=="refusal":
            assert report.pop("candidate")==pin
            switch = "recover = self.advised_turn!=self.loop_calls"
            assert source.read_text().count(switch)==1
            inverse = source.read_text().replace(switch,"recover = True")
            assert report.pop("ordinary_recovery")==sha256(inverse.encode()).hexdigest()
        else:
            assert report.pop("source")==pin
        if family=="variants":
            assert report["cases"]==list(V["CASES"]) and report["trials"]==264
            assert report["synthetic_state_seeds"]==[int(pin[:12],16)+i for i in range(12)]
        else:
            assert digest(report)==SAVED["matched"][family]["digest"], family
        reports[family]=report
    return pin, reports


def play(source, paid, info, index, report, seeds):
    mod, state = G["capture"](source,paid,info)
    rows = [(seed,case,V["experiment"](mod,state,seed,case)) for seed in seeds for case in V["CASES"]]
    own = [r for s,k,r in rows if s in report["synthetic_state_seeds"]]
    assert report["states"][index]==dict(cell=info[0],trials=len(own),positions=sorted({x[0] for x in own}),
                                         comparisons=sum(x[1] for x in own),notes=sum(x[2] for x in own))
    return rows


def main(work, paid, *sources):
    work.mkdir(parents=True,exist_ok=False)
    control, baseline = measure(BASE,work/"v27",paid)
    assert control==SAVED["tested"]["sha256"]
    result = {}
    for source in sources:
        name = source.stem
        pin,reports = measure(source,work/name,paid)
        new,old = reports.pop("variants"),baseline["variants"]
        assert reports=={k:r for k,r in baseline.items() if k!="variants"}
        legacy = P["PREV"]["legacy"](source,reports["decisions"])
        assert legacy["original_all_equal_assertion_passes"] and not legacy["changed"]
        seeds = sorted(set(new["synthetic_state_seeds"]+old["synthetic_state_seeds"]))
        assert len(seeds)==24
        pairs = {}
        for i,info in enumerate(G["STATES"]):
            before=play(BASE,paid,info,i,old,seeds)
            assert before==play(source,paid,info,i,new,seeds)
            pairs[info[0]]=dict(identical=len(before),digest=digest(before))
        assert sum(r["identical"] for r in pairs.values())==528
        assert sha256(source.read_bytes()).hexdigest()==pin
        result[name]=dict(sha256=pin,legacy_equal=True,untimed_omissions=legacy["omitted_controls"],seeds=seeds,pairs=pairs)
    return dict(control=control,matched=SAVED["matched"],decision_states=SAVED["decision_states"],results=result)


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
