"""Short checkout and cart checks for each cumulative step of the approved build."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

PLAN=Path(__file__).resolve().parent.parent/"v31-plan"
HANDOFF=json.loads((PLAN/"sources-Codex.json").read_bytes())["trials"]
V=runpy.run_path(str(PLAN/"denial-check-Codex.py"))
H=V["H"]
J=V["I"]["J"]
M=V["I"]["M"]


def check(path,label):
    raw=path.read_bytes()
    text=raw.decode("utf-8")
    pin=HANDOFF[label]
    assert len(raw)==pin["bytes"]<900000 and sha256(raw).hexdigest()==pin["sha256"]
    compile(text,"<stage>","exec")
    agent=H["BUILD"](text)
    do=V["cases"]()
    cases=M["cases"]()
    scenarios={}
    for route in ("direct","finish"):
        traces={k:H["branch"](agent,do[k],route) for k in ("deny","grant","literal","requested caption","cancel","failed")}
        for k in ("replace permission","purchase","cart only","grant"):
            traces[k+" choice"]=J["run"](agent,J["SPEC"][k],"last",route=="direct")
        for k in ("term first/under/1100","term second/under/1100","term first/at most/1100","released"):
            traces[k]=M["branch"](agent,cases[k],route)
        for k,row in traces.items():
            wanted=({"deny":"d","replace permission choice":"dp","cart only choice":"p"}.get(k)
                    or ("t" if k.startswith("term ") and "/under/" in k else ""))
            correct=all(op in label for op in wanted)
            assert row["correct"]==correct, (label,route,k,row)
            if not correct:assert row["charged"]>0
            scenarios[k+"/"+route]=dict(correct=correct,charged=row["charged"],steps=row["steps"],receipt=row["receipt"])
    return dict(**pin,passed=sum(v["correct"] for v in scenarios.values()),cases=len(scenarios),outcomes=scenarios)


def stages(root):
    results={name:check(root/(name+".py"),name) for name in ("base","d","dp","dpt")}
    assert [r["passed"] for r in results.values()]==[18,20,24,28]
    return results


if __name__=="__main__":
    assert __debug__
    root=Path(sys.argv[1])
    report=stages(root) if len(sys.argv)==2 else check(root,sys.argv[2])
    print(json.dumps(report,indent=1))
