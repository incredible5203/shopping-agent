"""Apply the earlier unmodified intake, choice, reserve and permission oracles to every final owner."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v32-plan"
BUILD = HERE.parent / "v32-build"
I = runpy.run_path(str(BUILD / "intake-Codex.py"))
C = runpy.run_path(str(OLD / "context-Codex.py"))
E = runpy.run_path(str(OLD / "intake-entry-Codex.py"))
D = runpy.run_path(str(BUILD / "stages-Codex.py"))
J = runpy.run_path(str(OLD / "interaction-Codex.py"))
read = lambda path: json.loads(path.read_bytes())
digest = lambda rows: sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def run(root):
    pins = read(HERE / "revised-Codex.json")["trials"]
    panel = read(BUILD / "intake-Codex.json")
    context = read(OLD / "context-Codex.json")
    stages = read(BUILD / "stages-Codex.json")
    accepted = dict(
        intake={k:panel["records"][v] for k,v in panel["reports"]["v32"]["records"].items()},
        context={k:context["legend"][v] for k,v in context["arms"]["sources/dtos"]["rows"].items()},
        entry=read(OLD / "intake-entry-Codex.json")["arms"]["dtos"]["rows"],
        stages={k:stages["records"][v] for k,v in stages["stages"]["dtos"]["rows"].items()})
    previous = read(OLD / "interaction-Codex.json")["arms"]["dtos"]
    out = {}
    for key in ("base", "r", "rep", "rop", "reop"):
        path = root / (key+".py")
        assert sha256(path.read_bytes()).hexdigest() == pins[key]["sha256"]
        agent = I["F"]["load"](str(path))
        observed = dict(
            intake=I["panel"](agent, I["scenarios"]()),
            context={k+"/"+route:C["S"]["run"](agent,s["spec"],s["pair"],route,0)
                     for (k,s),route in product(C["inputs"]().items(), ("direct","finish"))},
            entry={k+"/"+str(steps):E["run"](agent,s,steps)
                   for (k,s),steps in product(E["CASES"].items(), (10,12,16,24))},
            stages=dict(D["receipts"](agent)))
        observed["stages"].update(D["selections"](agent))
        rows = json.loads(json.dumps(observed))
        record = {}
        for label, group in accepted.items():
            actual = rows[label]
            assert actual == group, (key, label, [n for n in group if actual.get(n) != group[n]])
            record[label] = dict(cases=len(group), sha256=digest(actual))
        _, groups = J["group"](path)
        if key != "base":
            groups.update(J["O"]["measure"](path))
        assert groups.keys() == previous.keys()
        for name, group in groups.items():
            assert digest(group) == previous[name]["sha256"], (key, name)
            record["prior."+name] = dict(cases=len(group), sha256=digest(group))
        out[key] = record
    assert all(v == out["base"] for v in out.values())
    return dict(identical=list(out), per_arm=out["base"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])), indent=1))
