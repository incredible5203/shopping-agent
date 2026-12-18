"""Preserve original task oracles, including unsuccessful v32 and v33 paths, with no case edits."""
from itertools import product
from pathlib import Path
from hashlib import sha256
import runpy, json, sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v33-plan"
load = lambda name: runpy.run_path(str(OLD/(name+"-Codex.py")))
read = lambda path:json.loads(path.read_bytes())
P, B, M = map(load, ("preserve","basket-stores","budget"))
I,C,E,D,J,digest = (P[k] for k in ("I","C","E","D","J","digest"))
prev = read(OLD/"preserve-Codex.json")["per_arm"]
basket = read(HERE.parent/"v33-build/basket-Codex.json")["groups"]
budget = read(OLD/"budget-Codex.json")


def run(path):
    agent = I["F"]["load"](str(path))
    data = dict(
        intake=I["panel"](agent, I["scenarios"]()),
        context={k+"/"+route:C["S"]["run"](agent,s["spec"],s["pair"],route,0)
                 for (k,s),route in product(C["inputs"]().items(), ("direct","finish"))},
        entry={k+"/"+str(steps):E["run"](agent,s,steps)
               for (k,s),steps in product(E["CASES"].items(), (10,12,16,24))},
        stages=dict(D["receipts"](agent)))
    data["stages"].update(D["selections"](agent))
    _, earlier = J["group"](path)
    if path.stem!="base":
        earlier.update(J["O"]["measure"](path))
    data.update({"prior."+k:r for k,r in earlier.items()})
    assert data.keys()==prev.keys()
    data.update(duties=B["S"]["E"]["panel"](agent),
        optional={("direct" if d else "finish")+" / "+case:B["S"]["scenario"](agent,case,d)
                  for case in B["S"]["PREFERENCES"] for d in (True,False)},
        responsive={case+("/direct" if d else "/finish"):B["shop"](agent,spec,d)
                    for case,spec in B["TRIALS"].items() for d in (True,False)})
    data.update({"budget."+k:v for k,v in M["collect"](agent).items()})
    return json.loads(json.dumps(data))


def main(root,manifest):
    pins = read(manifest)["trials"]
    reference = dict(prev,**basket)
    for k,panel in budget["arms"]["reop"]["panels"].items():
        reference["budget."+k] = dict(cases=panel["cases"],sha256=digest(
            {key:budget["legend"][value] for key,value in panel["rows"].items()}))
    results = {}
    for key in ("base","dcis"):
        path = root/(key+".py")
        assert sha256(path.read_bytes()).hexdigest() == pins[key]["sha256"]
        rows = run(path)
        if key == "base": base = rows
        assert rows.keys()==reference.keys()
        groups = {}
        for label,group in rows.items():
            ref = reference[label]
            assert len(group)==ref["cases"] and group.keys()==base[label].keys()
            if key=="base": assert digest(group)==ref["sha256"],label
            delta = {n:dict(before=base[label][n],after=row) for n,row in group.items() if row != base[label][n]}
            groups[label] = dict(cases=len(group),sha256=digest(group),changes=delta)
            if delta:print(key,label,len(delta),list(delta)[:4],file=sys.stderr,flush=True)
        results[key]=dict(pin=pins[key],groups=groups)
    return dict(arms=results)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
