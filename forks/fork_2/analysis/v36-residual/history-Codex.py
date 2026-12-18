"""Investigate any mismatch of a historic choice signature at field and action level."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v36-plan"
L=runpy.run_path(str(OLD/"choice-legacy-Codex.py"))
P,O=L["P"],L["O"]
prior=json.loads((OLD/"choice-joint-Codex.json").read_bytes())["arms"]["qrsec"]["legacy"]
def evaluate(path):
    _,groups=P["evaluate"](("trial",path))
    agent=O["F"]["load"](str(path))
    owners={layout+"/"+key+"/"+route:O["play"](agent,spec,route,reverse=layout=="opposed")
        for layout in ("same","opposed") for key,spec in O["cases"]().items() for route in ("direct","finish")}
    return path.stem,groups,owners


def compare(paths):
    results={}
    with ProcessPoolExecutor(3) as pool:
        for i,(tag,groups,owners) in enumerate(pool.map(evaluate,paths)):
            if not i:
                original=groups
                first=owners
                assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v36.py").read_bytes()
                assert len(first)==sum(r["correct"] for r in first.values())==104
            results[tag]=dict(sha256=sha256(paths[i].read_bytes()).hexdigest(),panels={},
                owners_changed=[k for k in first if first[k]!=owners[k]])
            for name,rows in groups.items():
                was=original[name]
                summary=P["W"]["score"](was,rows)
                if not i:assert summary==prior["panels"][name],name
                if i and summary["observations"]==prior["panels"][name]["observations"]:continue
                altered={k:[a for a in b if b[a]!=was[k].get(a)] for k,b in rows.items() if b!=was[k]}
                summary["differences"]=altered
                summary["example"]={k:[was[k],rows[k]] for k in list(altered)[:2]}
                results[tag]["panels"][name]=summary
                if i:print(tag,name,len(altered),summary["passed"],len(summary["protected"]),len(summary["changed_ambiguous"]),file=sys.stderr)
    return results

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(list(map(Path,sys.argv[1:]))),indent=1))
