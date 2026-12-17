"""Cross the changes on fixed inputs and report each changed action against scr."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import runpy, json, sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
J=runpy.run_path(str(OLD/"integration-Codex.py"))
L=runpy.run_path(str(OLD/"loop-Codex.py"))
digest=J["S"]["digest"]
prior=J["read"]("integration")["arms"]


def evaluate(job):
    path,root,pin=job
    J["PIN"][path.stem]=pin
    name,result=J["evaluate"]((path,root))
    result["full_loop"]=L["loop"](path)
    return name,result


def main(work,paid,manifest):
    pins=manifest["trials"]
    reports={}
    order=["scr"]+[k for k in pins if k!="scr"]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name,result in pool.map(evaluate,[(work/(k+".py"),paid,pins[k]) for k in order]):
            print(name,flush=True,file=sys.stderr)
            if name=="scr":
                base=result
            groups={k:J["summary"](v,base["groups"][k]) for k,v in result["groups"].items()}
            previous={k:J["S"]["summarize"](v,base["prior"][k]) for k,v in result["prior"].items()}
            if name in ("base","scr"):
                for k,r in groups.items():
                    assert r["digest"]==prior[name]["groups"][k]["digest"]
            for item in previous.values():
                for change in item["differences"].values():
                    for row in change.values():
                        row.pop("debug",None)
            amounts=result["threshold"]
            delta={k:dict(before=base["threshold"][k],after=v) for k,v in amounts.items()
                   if v!=base["threshold"][k]}
            prices=Counter(cases=len(amounts),correct=sum(v["ok"] for v in amounts.values()),
                           unsafe=sum(v["unauthorized"] for v in amounts.values()))
            for pair in delta.values():
                a,b=pair.values()
                prices.update(gain=b["ok"] and not a["ok"],loss=a["ok"] and not b["ok"],
                              changed_success=a["ok"],new_charge=b["charged"]>a["charged"],
                              increased=b["contacts"]!=a["contacts"] or any(b[k]>a[k] for k in ("steps","edits","attempts","cost")))
            fixed={k for k,v in result["fixed"].items() if v!=base["fixed"][k]}
            loop=result["full_loop"]
            diff={k:v for k,v in loop.items() if v!=base["full_loop"][k]}
            reports[name]=dict(sha256=pins[name]["sha256"],groups=groups,prior=previous,
               fixed=result["fixed"],changed_fixed=sorted(fixed),dispatch_equal=result["dispatch"]==base["dispatch"],
               prices=prices,price_deltas=delta,full_loop=dict(cases=len(loop),correct=sum(r["ok"] for r in loop.values()),
               calls=sum(r["model_calls"] for r in loop.values()),steps=sum(r["steps"] for r in loop.values()),
               changed=diff,changed_success=[k for k in diff if base["full_loop"][k]["ok"]]))
    return J["index"](dict(arms=reports,control="scr",method="Controlled routes on the same fixtures, with actual local store calls. Suites overlap."))


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_bytes())),indent=2))
