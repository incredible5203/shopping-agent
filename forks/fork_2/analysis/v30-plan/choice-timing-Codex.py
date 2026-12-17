"""Restrict timing-alias tests to the histories that actually contain a choice summary."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
LOAD=lambda x: runpy.run_path(str(HERE/x))
CHECK=LOAD("choice-check-Codex.py")
H=LOAD("choice-history-Codex.py")
A,R=H["A"],H["R"]


def main(root):
    R["PLAN"]["HISTORY"]=A["read"](H["OLD"]/"results-Codex.json")["cells"]
    candidates=CHECK["variants"]()
    rows=[]
    with TemporaryDirectory() as work:
        paths={}
        for name in ("broad","guarded","combined"):
            paths[name]=Path(work)/(name+".py")
            paths[name].write_text(candidates[name])
        for group in A["CELLS"]:
            for path,ep,disk,calls in R["records"]("v29",root,group):
                assert A["sha"](path)==H["C"]["PIN"]
                calls.sort(key=lambda r:r["call"])
                steps=[]
                for c in calls:
                    try:
                        brief=json.loads(c["response"]["choices"][0]["message"]["content"])
                    except (KeyError,ValueError,TypeError):
                        continue
                    if not isinstance(brief,dict):continue
                    steps.extend(p["step"] for p in (brief.get("process") or [])
                        if isinstance(p,dict) and p.get("when")=="choose" and p.get("step"))
                if not steps:continue
                expected=H["EXPECTED"][group,ep["task"]]
                control,_,_,states=H["measure"](path,ep,disk,calls,expected,None)
                assert control==expected["v29"]
                arms={}
                for name,p in paths.items():
                    result,_,_,_=H["measure"](p,ep,disk,calls,expected,states)
                    arms[name]={k:result.get(k) for k in ("exact","reason","matched","prefix")}
                rows.append(dict(group=group,task=ep["task"],credit=expected["credited"],steps=steps,arms=arms))
        return dict(pins={n:A["sha"](p) for n,p in paths.items()}, histories=rows)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
