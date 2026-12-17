"""Interleave repeated local stores and distinguish CPU time from model and validator charges."""
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter_ns,process_time_ns
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/"independent-Codex.py"))
CASES=I["cases"]()
CELLS={"preserved":["direct","method","quoted","approved","release","noResearch"],
       "restricted":["veto","checkout","imperative","person","withdraw","missingDuty"]}


def measure(agent,group):
    start=perf_counter_ns()
    cpu=process_time_ns()
    rows=[I["exercise"](agent,CASES[label],multi,route) for label in CELLS[group]
          for multi in (False,True) for route in ("finish","direct")]
    used=process_time_ns()-cpu
    elapsed=perf_counter_ns()-start
    assert all(not r["cost"] and not r["model_attempts"] and not r["offline_responses"] for r in rows)
    return dict(cpu_ms=round(used/1e6,3),wall_ms=round(elapsed/1e6,3)),dict(
        tasks=len(rows),successful=sum(not r["errors"] for r in rows),
        contacts=sum(len(r["contacts"]) for r in rows),edits=sum(r["edits"] for r in rows),
        checkouts=sum(r["checkout"] for r in rows),end_without_buying=sum(r["state"]=="declined" for r in rows),
        units=sum(sum(r["order"].values()) for r in rows),steps=sum(r["steps"] for r in rows),
        charged_cents=sum(r["charged"] for r in rows),inference_usd=0,validator_usd=0,
        digest=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())


def main(work):
    paths={"control":I["BASE"],**{k:work/(k+".py") for k in ("short","raw","proposed")}}
    agents={k:I["F"]["load"](str(path)) for k,path in paths.items()}
    result={}
    for group in CELLS:
        expected={k:measure(agent,group)[1] for k,agent in agents.items()}
        assert expected["control"]==expected["short"] and expected["raw"]==expected["proposed"]
        if group=="preserved":
            assert expected["control"]==expected["proposed"]
        runs={k:[] for k in paths}
        names=list(paths)
        for i in range(8):
            order=names[i%4:]+names[:i%4]
            for k in order if i<4 else reversed(order):
                times,actions=measure(agents[k],group)
                assert actions==expected[k]
                runs[k].append(times)
        result[group]={k:dict(outcomes=expected[k],samples=series,
                        median_cpu_ms=median(r["cpu_ms"] for r in series),
                        median_wall_ms=median(r["wall_ms"] for r in series)) for k,series in runs.items()}
    return dict(sha256={k:sha256(p.read_bytes()).hexdigest() for k,p in paths.items()},
                groups=CELLS,results=result,method="Milliseconds per 24 local episodes, one warmup, eight rotated batches. Wall time includes scheduler contention.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
