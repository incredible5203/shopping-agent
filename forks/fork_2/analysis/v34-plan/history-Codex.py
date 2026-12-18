"""Count executed source lines on complete real traces, without synthesizing continuations."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json, runpy, sys

HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE.parent/"v30-plan/choice-history-Codex.py"))
A,R,LIB = (G[k] for k in ("A","R","LIB"))
I = A["I"]
LINES = {2306:"blocked_cart",2327:"blocked_checkout",2333:"before_dispatch",2497:"brief_terms",
         2589:"active_store_test",2592:"cleared_terms",7977:"new_offer",8015:"choice_restore",
         8636:"delivered",8658:"payment_condition",8672:"generic_release",8677:"cancellation",
         8679:"edit_only_test",8684:"payment_hold",8690:"joint_stop",13829:"term_check",
         13830:"active_term",14194:"refusal_ledger"}


def measured(path,ep,disk,calls,clock,states):
    monitor = sys.monitoring
    tool = monitor.COVERAGE_ID
    counts = Counter()
    def event(code,line):
        if line in LINES: counts[LINES[line]] += 1
    original = LIB["replay"]
    def observe(helper,slot,records,current):
        module = helper["run"].__globals__["module_for"](slot)
        # The archival tracer wraps Loom.act. Monitor the inherited method it calls.
        methods = [getattr(module.Runtime if name=="act" else module.Loom,name).__code__ for name in
                   ("act","read_budget","record_spending","offer_choices","note_reply","purchase_hold","checkout_refused")]
        executable = {n for code in methods for _,_,n in code.co_lines()}
        assert not LINES.keys()-executable, LINES.keys()-executable
        monitor.use_tool_id(tool,"local evidence")
        try:
            monitor.register_callback(tool,monitor.events.LINE,event)
            for code in methods: monitor.set_local_events(tool,code,monitor.events.LINE)
            return original(helper,slot,records,current)
        finally:
            for code in methods: monitor.set_local_events(tool,code,0)
            monitor.register_callback(tool,monitor.events.LINE,None)
            monitor.free_tool_id(tool)
    LIB["replay"] = observe
    try:
        result = I["trace"](path,ep,disk,calls,clock,states)
    finally:
        LIB["replay"] = original
    return result, counts


def group(job):
    archive,base,trial,cell,offset,parts = job
    R["PLAN"]["HISTORY"] = A["read"](G["OLD"]/"results-Codex.json")["cells"]
    out = []
    for i,(path,ep,disk,calls) in enumerate(R["records"]("v29",archive,cell)):
        if i%parts != offset: continue
        assert A["sha"](path)==A["PINS"]["v29"]
        calls.sort(key=lambda c:c["call"])
        expected = G["EXPECTED"][cell,ep["task"]]
        clock = expected["clock"]=="provider estimate"
        native = I["trace"](path,ep,disk,calls,clock)
        states = native.pop("states")
        assert native == {k:v for k,v in expected["v29"].items() if k!="observed"} and native["exact"]
        baseline = I["trace"](base,ep,disk,calls,clock,states)
        baseline.pop("states",None)
        assert baseline==native,(cell,ep["task"],baseline,native)
        actual,hits = measured(trial,ep,disk,calls,clock,states)
        actual.pop("states",None)
        assert actual==baseline and actual["matched"]==len(calls) and actual["prefix"]==len(disk["calls"]), (cell,ep["task"],actual,baseline)
        out.append(dict(cell=cell,task=ep["task"],credit=expected["credited"],requests=len(calls),
                        actions=len(disk["calls"]),contacts=len(disk["messages"]),hits=hits))
    return out


def main(root,manifest,archive):
    pin = A["read"](manifest)
    base,trial = root/"base.py",root/(pin["selected"]+".py")
    assert A["sha"](base)==pin["control"] and A["sha"](trial)==pin["trials"][pin["selected"]]["sha256"]
    jobs = [(archive,base,trial,cell,i,count) for cell in A["CELLS"] for count in
            (3 if cell in ("AE","smoke-single") else 1,) for i in range(count)]
    with ProcessPoolExecutor(2) as pool:
        rows = sorted((r for g in pool.map(group,jobs) for r in g),key=lambda r:(r["cell"],r["task"]))
    assert len(rows)==74 and {(r["cell"],r["task"]) for r in rows}==G["EXPECTED"].keys()
    totals = {k:sum(r[k] for r in rows) for k in ("credit","requests","actions","contacts")}
    assert totals==dict(credit=51,requests=1392,actions=2569,contacts=204)
    counts = {tag:sum(r["hits"][tag] for r in rows) for tag in LINES.values()}
    return dict(control=A["sha"](base),candidate=A["sha"](trial),exact=len(rows),
                totals=totals,lines=LINES,counts=counts,episodes=rows)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
