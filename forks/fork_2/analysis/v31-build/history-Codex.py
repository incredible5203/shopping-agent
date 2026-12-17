"""Run installed v31 on exact v29 continuations, measuring the new decisions at source."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v31-plan"
PINS=json.loads((PLAN/"sources-Codex.json").read_bytes())["trials"]
SOURCE=FORK/"dist/agent.py"
BASE=FORK/"agent_v30.py"
G=runpy.run_path(str(HERE.parent/"v30-plan/choice-history-Codex.py"))
A,R,LIB=G["A"],G["R"],G["LIB"]
I=A["I"]
LINES={2585:"continuity_test",2590:"active_amount_check",2591:"amount_clear",
       7976:"fresh_offer",8010:"verified_selection_gate",8014:"restriction_restored",
       8633:"delivered_reply",8637:"condition_parse",8639:"condition_set",
       8660:"instruction_read",8664:"new_hold"}


def measured(ep,disk,calls,clock,states):
    monitor=sys.monitoring
    tool=monitor.COVERAGE_ID
    counts=Counter()
    def event(code,line):
        if line in LINES:counts[LINES[line]]+=1
    original=LIB["replay"]
    def observe(helper,slot,records,current):
        module=helper["run"].__globals__["module_for"](slot)
        methods=[getattr(module.Loom,name).__code__ for name in
                 ("same_instruction","record_spending","offer_choices","note_reply")]
        assert set(LINES)<={ln for code in methods for _,_,ln in code.co_lines()}
        monitor.use_tool_id(tool,"frozensource")
        try:
            monitor.register_callback(tool,monitor.events.LINE,event)
            for code in methods:monitor.set_local_events(tool,code,monitor.events.LINE)
            return original(helper,slot,records,current)
        finally:
            for code in methods:monitor.set_local_events(tool,code,0)
            monitor.register_callback(tool,monitor.events.LINE,None)
            monitor.free_tool_id(tool)
    LIB["replay"]=observe
    try:
        result=I["trace"](SOURCE,ep,disk,calls,clock,states)
    finally:
        LIB["replay"]=original
    return result,counts


def group(job):
    archive,cell,offset,parts=job
    R["PLAN"]["HISTORY"]=A["read"](G["OLD"]/"results-Codex.json")["cells"]
    assert A["sha"](SOURCE)==PINS["dpt"]["sha256"] and A["sha"](BASE)==PINS["base"]["sha256"]
    out=[]
    for i,(path,ep,disk,calls) in enumerate(R["records"]("v29",archive,cell)):
        if i%parts!=offset:continue
        assert A["sha"](path)==A["PINS"]["v29"]
        calls.sort(key=lambda c:c["call"])
        expected=G["EXPECTED"][cell,ep["task"]]
        clock=expected["clock"]=="provider estimate"
        reference={k:v for k,v in expected["v29"].items() if k!="observed"}
        native=I["trace"](path,ep,disk,calls,clock)
        states=native.pop("states")
        assert native==reference and native["exact"]
        baseline=I["trace"](BASE,ep,disk,calls,clock,states)
        baseline.pop("states",None)
        assert baseline==native
        actual,hits=measured(ep,disk,calls,clock,states)
        actual.pop("states",None)
        assert actual==baseline and actual["matched"]==len(calls) and actual["prefix"]==len(disk["calls"])
        out.append(dict(cell=cell,task=ep["task"],credit=expected["credited"],requests=len(calls),
             actions=len(disk["calls"]),contacts=len(disk["messages"]),hits=hits))
    return out


def main(root):
    jobs=[(root,cell,i,count) for cell in A["CELLS"] for count in
          (3 if cell in ("AE","smoke-single") else 1,) for i in range(count)]
    with ProcessPoolExecutor(2) as pool:
        rows=sorted((r for g in pool.map(group,jobs) for r in g),key=lambda r:(r["cell"],r["task"]))
    assert len(rows)==74 and {(r["cell"],r["task"]) for r in rows}==G["EXPECTED"].keys()
    totals={k:sum(r[k] for r in rows) for k in ("credit","requests","actions","contacts")}
    assert totals==dict(credit=51,requests=1392,actions=2569,contacts=204)
    counts={tag:sum(r["hits"][tag] for r in rows) for tag in LINES.values()}
    assert counts["delivered_reply"]==counts["instruction_read"]>0 and counts["fresh_offer"]>0
    return dict(control=A["sha"](BASE),installed=A["sha"](SOURCE),exact=len(rows),
                totals=totals,lines=LINES,counts=counts,episodes=rows)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
