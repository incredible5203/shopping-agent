"""Recheck the original controlled yarn retries, including their acknowledgement and explicit correction controls."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
P=Path("forks/fork_2/analysis/v62-plan")
R=runpy.run_path(str(P/"retry-Codex.py"))
Y=R["Y"]
B=Y["B"]


def main(root):
    base=json.loads((P/"retry-Codex.json").read_bytes())["u61"]["rows"]
    reports={}
    for arm in ("u62","scope"):
        pair=Y["L"]["load"](str(root/"arms"/(arm+".py")))
        totals={}
        rows={}
        for strict in (False,True):
            play=R["fixture"](strict)
            group="explicit" if strict else "signoff"
            c=Counter()
            for n,label,ans in product((1,2),("author","failed"),R["ANSWERS"]):
                key=f"{group}/{n}/{label}/{ans}"
                row=play(pair,n,19,"inactive",label,ans)
                rows[key]=row
                before=base[key]
                assert row["messages"]==before["messages"] and row["cart"]==before["cart"]
                if arm=="scope" and group=="signoff" and ans=="neutral":
                    assert before["errors"]==["charge"] and not row["errors"] and not row["bills"]
                    assert row["actions"][:-1]==before["actions"][:-1] and row["reason"]=="No order placed."
                    assert len(row["models"])<=len(before["models"])
                else:assert row==before,(arm,key)
                c.update(row["errors"])
                c.update(cases=1,correct=not row["errors"],valid=bool(row["bills"]) and not row["errors"])
            totals[group]=c
        reports[arm]=dict(summary=totals,digest=B["H"](rows),changes={k:v for k,v in rows.items() if v!=base[k]})
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
