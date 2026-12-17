"""Trace v30 choice execution using the existing immutable replay proxy on the nine active histories."""
from collections import Counter
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"structure-Codex.py"))
FORK=S["FORK"]
PLAN=HERE.parent/"v30-plan"
G=runpy.run_path(str(PLAN/"choice-history-Codex.py"))
R,A,EXP=G["R"],G["A"],G["EXPECTED"]


def observed(path,ep,disk,rows,expected,states):
    previous=A["SOURCES"]["v29"]
    A["SOURCES"]["v29"]=path
    counts=Counter()
    def trace(frame,event,arg):
        name=frame.f_code.co_qualname
        if not name.startswith("Interview.offer_choices"):return
        if event=="line" and frame.f_lineno in (7909,7933,7942,7947):
            if frame.f_lineno==7909:
                counts["offer_step"]+=1
                counts["multiple" if len(frame.f_locals["self"].items)>1 else "single"]+=1
            if frame.f_lineno==7933 and frame.f_locals["tokens"] is None:counts["lazy_single"]+=1
            if frame.f_lineno==7942 and name.endswith(".<genexpr>"):counts["topic_generator_lines"]+=1
            if frame.f_lineno==7947 and name.endswith(".rank"):counts["rank_lines"]+=1
        if event=="return" and frame.f_lineno==7932 and arg is False:
            assert not frame.f_locals["ids"]
            counts["empty_exit"]+=1
        return trace
    old=sys.gettrace()
    try:
        if path.name=="agent.py":sys.settrace(trace)
        r=A["trace"]("v29",ep,disk,rows,expected["clock"]=="provider estimate",states)
    finally:
        sys.settrace(old)
        A["SOURCES"]["v29"]=previous
    state=r.pop("states",None)
    assert r==expected["v29"] and r["exact"]
    return counts,state


def main(root):
    S["installed"]()
    R["PLAN"]["HISTORY"]=A["read"](G["OLD"]/"results-Codex.json")["cells"]
    pending={(r["cell"],r["task"]):r for r in A["read"](PLAN/"choice-history-Codex.json")["episodes"] if r["histories"]}
    cases=[]
    for cell in A["CELLS"]:
        for path,ep,disk,rows in R["records"]("v29",root,cell):
            k=cell,ep["task"]
            if k not in pending:continue
            assert A["sha"](path)==S["PIN"]
            rows.sort(key=lambda r:r["call"])
            expected=EXP[k]
            _,states=observed(path,ep,disk,rows,expected,None)
            counts,_=observed(FORK/"dist/agent.py",ep,disk,rows,expected,states)
            ref=pending[k]["arms"]["trial"]["operations"]
            assert counts["empty_exit"]==ref.get("no_ids",0) and counts["offer_step"]==ref["offer"]
            assert counts["multiple"]+counts["lazy_single"]==ref.get("step_spellings",0)
            cases.append(dict(cell=cell,task=ep["task"],credit=expected["credited"],requests=len(rows),
                              actions=len(disk["calls"]),counts=counts))
    assert len(cases)==len(pending)==9
    totals=sum((r["counts"] for r in cases),Counter())
    assert totals["offer_step"]==85 and totals["empty_exit"]==31
    assert totals["multiple"]+totals["lazy_single"]==74 and totals["rank_lines"]>0
    return dict(control=S["PIN"],installed=S["FINAL"],adapter="Loom.run",
                exact=len(cases),credited=sum(r["credit"] for r in cases),
                counts=totals,episodes=cases)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
