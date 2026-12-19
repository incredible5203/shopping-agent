"""Independent operator and state checks. Apply the same original approval, cart and fee oracles."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from collections import Counter
import runpy,sys,json
A=Path("forks/fork_2/analysis")
P=A/"v54-plan"
S=runpy.run_path(str(P/"shops-Codex.py"))
V=runpy.run_path(str(P/"operations-Codex.py"))
R=runpy.run_path(str(P/"reasons-Codex.py"))
B=runpy.run_path(str(A/"v54-build/boundaries-Codex.py"))
OLD=V["OLD"]


def probe(pair):
    results={}
    extra={
      "both alternative":("Don't edit my cart. I’ll cover the cost myself.",False,False),
      "both reversed":("Please leave checkout to me. Do not modify the basket.",False,False),
      "just payment":("I will settle the bill myself.",True,False),
      "just edit":("Do not modify the basket.",False,True),
      "just freight":("I will pay for freight myself. Please pay for the goods.",True,True),
      "quote":('The printed title is "I’ll cover the cost myself".',True,True),
      "reopened":("Please do not pay. I have changed my mind. Please pay for everything now.",True,True),
      "different":("I will settle up myself.",True,False),
      "permission":("Leave the cart alone. Check out the existing items.",False,True),
      "gift":("It’s a present. Do not edit my cart. Please do not pay.",False,False),
    }
    prior=OLD["one"].__globals__["CASES"]
    try:
        OLD["one"].__globals__["CASES"]=extra
        for key,op,count in product(extra,("pay","add","remove","increase"),(1,2)):
            row=OLD["one"](pair,key,op,count,"normal")
            results[f"{key}/{op}/{count}"]=row
    finally:OLD["one"].__globals__["CASES"]=prior
    return results


def exercise(root,arm):
    pair=S["load"](root,arm)
    action=probe(pair)
    schemas=R["examples"](pair)
    boundaries=B["measure"](root/"arms"/(arm+".py"))
    return dict(actions=action,schemas=schemas,boundaries=boundaries)


def main(root,arms):
    assert arms[0]=="u54"
    output={}
    reference=json.loads((A/"v54-build/boundaries-Codex.json").read_bytes())["rows"]
    for arm in arms:
        results=exercise(root,arm)
        if arm=="u54":baseline=results
        changes={section:{k:row for k,row in rows.items() if arm=="u54" or row!=baseline[section][k]}
                 for section,rows in results.items()}
        assert json.loads(json.dumps(results["boundaries"]))==reference
        faults=[k for k,v in results["schemas"].items() if v["classified"]!="decline"]
        diff=Counter()
        for k,r in results["actions"].items():
            old=baseline["actions"][k]
            diff.update([r["result"]])
            diff.update(gains=r["result"]=="correct" and old["result"]!="correct",
                        lost_success=r["result"]!="correct" and old["result"]=="correct",
                        changed_allowed=old["allowed"] and r["calls"]!=old["calls"])
        output[arm]=dict(changes=changes,ambiguous=faults,operations=diff)
        print(arm,diff,faults,file=sys.stderr,flush=True)
    return output


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
