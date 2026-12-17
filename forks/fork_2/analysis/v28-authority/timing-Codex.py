"""Interleave CPU samples, keeping store traces identical within each treatment."""
import json,sys,runpy,time
from pathlib import Path
from statistics import median
from hashlib import sha256

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"flow-Codex.py"))
F,D,I,R=(X[k] for k in ("F","D","I","revision"))
pins=json.loads((HERE/"trial-Codex.json").read_bytes())["trials"]


def main(work):
    agents={}
    for k in ("scr","nw","nf"):
        path=work/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[k]["sha256"]
        agents[k]=F["load"](str(path))
    original=I["cases"]()
    answers=R["cases"]()
    def batch(agent,group):
        rows=[]
        for _ in range(3):
            for multi in (False,True):
                for route in ("direct","finish"):
                    if group=="preserved":
                        row=I["exercise"](agent,original["release"],multi,route)
                    elif group=="now":
                        row=I["exercise"](agent,original["deniedRelease"],multi,route)
                    else:
                        row=R["exercise"](D,agent,answers["waitreject"],multi,route)
                    assert not row["model_attempts"] and not row["cost"]
                    rows.append(row["calls"])
        return rows
    result={}
    for group in ("preserved","now","hearing"):
        expected={k:batch(a,group) for k,a in agents.items()}
        assert expected["nf"]==expected["nw"]
        assert (expected["nf"]==expected["scr"])==(group=="preserved")
        samples={k:[] for k in agents}
        keys=list(agents)
        for i in range(12):
            order=keys[i%3:]+keys[:i%3]
            for k in order if i%2 else reversed(order):
                start=time.process_time_ns()
                rows=batch(agents[k],group)
                elapsed=time.process_time_ns()-start
                assert rows==expected[k]
                samples[k].append(round(elapsed/12e6,4))
        result[group]={k:dict(median_ms=median(v),samples_ms=v) for k,v in samples.items()}
    return dict(pins={k:pins[k]["sha256"] for k in agents},groups=result,
                method="CPU milliseconds per local episode from 12 interleaved batches of 12. Imports excluded. Durations vary with host and path.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
