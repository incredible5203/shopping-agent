"""Audit installed bytes, independent receipts and the repeated control comparisons."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent/"v34-plan"
C = runpy.run_path(str(PLAN/"sources-Codex.py"))
PIN = "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
REPEAT = "gates matrix grid seller-revision intake-final past paired compare endpoints reserve structure preserve history joint handoff choice-final choice-trace-final stock-final stock-language-final stock-binding-final stock-budget stock-phrases intake-window".split()
read = lambda name, where=HERE: json.loads((where/(name+"-Codex.json")).read_bytes())


def check_rows(key, rows, store):
    old, new = (rows[arm] for arm in ("v33", "v34"))
    assert old.keys() == new.keys()
    tag = "failures" if key=="choice" else "faults"
    def unpack(ref):
        row = store[ref]
        return row["public"], set((row["public"] if key=="entry" else row)[tag])
    totals = {}
    for name,refs in (("v33",old),("v34",new)):
        complete, faults = 0,Counter()
        for case,ref in refs.items():
            public, errors = unpack(ref)
            previous, prior = unpack(old[case])
            assert errors <= prior, (key,case,errors,prior)
            if not prior:
                assert public == previous, (key,case)
            complete += not errors
            faults.update(errors)
        totals[name] = dict(clean=complete,faults=dict(sorted(faults.items())))
    return dict(cases=len(old), **totals)


def evidence():
    results = {}
    for name, expected in (("entry",(40,24,38)),("stock",(141,74,103)),("choice",(260,124,204))):
        data = read(name)
        arms = data["arms"]
        v = arms["v34"]
        if name=="entry":
            assert data["pins"][1]==[899816,PIN] and not data["losses"] and not data["protected"]
            assert data["failures"]["v34"]==["choice/compound","choice/self"]
            rows = arms
        else:
            assert v.get("pin",v)["sha256"] == PIN and not v["losses"] and not v["more"]
            assert arms["sticky"]["losses"]
            rows = {k:a["rows"] for k,a in arms.items()}
        result = check_rows(name,rows,data["records"])
        assert (result["cases"],result["v33"]["clean"],result["v34"]["clean"]) == expected
        results[name] = result
    return results


def main(work):
    base = C["A"]["control"]().encode()
    for path in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show","331a517fd:forks/fork_2/"+path])==base
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/"arms"
        pins = C["generate"](root)
        assert pins==read("sources",PLAN)
        raw = (root/"dcis.py").read_bytes()
    assert len(raw) == 899816 and sha256(raw).hexdigest() == PIN
    assert raw == (FORK/"agent.py").read_bytes() == (FORK/"dist/agent.py").read_bytes()
    if (FORK/"agent_v34.py").exists():
        assert raw == (FORK/"agent_v34.py").read_bytes()
    report = read("build")
    assert report["ok"] and report["artifact_sha256"] == PIN and report["artifact_bytes"] == len(raw)
    assert report["size_ok"] and report["agent_main"] and report["similarity_ok"]
    assert not any(report[k] for k in ("security_faults","explanatory_text","identity_findings","team_identity"))
    copies = {}
    for name in REPEAT:
        path = PLAN/(name+"-Codex.json")
        data = path.read_bytes()
        if work:
            assert data == (work/(name+".json")).read_bytes(), name
        copies[name] = sha256(data).hexdigest()
    assert read("gates",PLAN)["team"][-1]=="worst 0"
    assert read("audit",PLAN)["development"]==pins["trials"]["dcis"]
    return dict(control=pins["control"],installed=pins["trials"]["dcis"],
                fresh=evidence(),repeated=copies,release=False)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    args = [Path(p) for p in sys.argv[1:] if p!="--release"]
    assert len(args)<=1
    print(json.dumps(main(args[0] if args else None),indent=1))
    if "--release" in sys.argv:
        raise SystemExit("Release blocked by forbidden edits and payments in independent stores")
