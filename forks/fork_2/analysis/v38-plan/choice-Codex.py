"""Preserve original multi-owner grading, including the ungraded observations."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json,sys,runpy

HERE=Path(__file__).resolve().parent
P=HERE.parent/"v36-residual"
L=runpy.run_path(str(P/"choice-extended-Codex.py"))
PIN=json.loads((P/"final-choice-Codex.json").read_bytes())["arms"]["external"]["panels"]


def evaluate(job):
    return L["probe"](job)


def run(paths):
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v37.py").read_bytes()
    reports={}
    with ProcessPoolExecutor(2) as pool:
        for name,arm,shop in pool.map(evaluate,[(p.stem,p) for p in paths]):
            if not reports:
                base=shop
                assert all(PIN[g]["observations"]==L["Q"]["digest"](rows) for g,rows in shop.items())
            reports[name]=arm
            metrics=arm["panels"]={g:L["Q"]["score"](base[g],r) for g,r in shop.items()}
            arm["example"]={g:{k:[base[g][k],shop[g][k]] for k in (r["gains"]+r["changed_ambiguous"])[:1]}
                            for g,r in metrics.items() if r["gains"] or r["changed_ambiguous"]}
            print(name,[(k,r["passed"],len(r["changed_ambiguous"]),len(r["losses"])) for k,r in metrics.items()],file=sys.stderr)
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
