"""Trace selected buyer revisions and explicit stops against the full public controls."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"observe-Codex.py"))
C=P["C"]
def main(root):
    data=json.loads((root/"answers.json").read_bytes())
    first=json.loads((HERE/"first-answers-Codex.json").read_bytes())
    assert data["answers"]==first["answers"] and data["clauses"]==first["clauses"]
    play=C["play"]
    env=play.__globals__
    env.update(CODE="p-57ad31",COST=1379,FEE=108,ASK="May I check out?")
    P["observe"].__globals__["FIELDS"].extend(["checkout_terms","refused_baskets"])
    result={}
    for key in ("u50","ab"):
        agent=C["S"]["F"]["load"](str(root/"arms"/(key+".py")))
        cases={}
        for label in data["answers"]:
            answer,approve,new=data["answers"][label]
            cap=1487 if label=="new lower" else 1486
            env.update(APPROVAL=answer if approve else C["APPROVAL"],CAP=C["CAP"].format(cap))
            i=f"12/0/{cap}/{label}"
            row=P["observe"](agent,lambda:play(agent,12,data["clauses"][0],new or cap,answer,False))
            assert json.loads(json.dumps({k:v for k,v in row.items() if k!="events"}))==data["rows"][key][i]
            cases[label]=row
        result[key]=cases
    return result
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    sys.argv.append("--duty")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
