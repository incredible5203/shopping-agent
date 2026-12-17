"""Alternate warmed calls between frozen and scratch bytes. Count helper calls only outside timing."""
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import runpy
import sys
import time
import tracemalloc

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE/"source-Codex.py"))
D = runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
F = D["F"]


def setup(path):
    agent = F["load"](str(path))
    ep,store = D["setup"](agent,"Buy one cardigan.",[],[],limit=0)
    assert ep.run_cart({D["BROWN"]:1},[],1)
    page = [F["LIB"]["listing"]("p-g"+str(80000+i),"Meters",900+i,{"range":"5 m","shape":"square"})
            for i in range(128)]
    def snapshot():
        return (ep.step, ep.msg_used, ep.cost, ep.buys, tuple(store.calls), dict(ep.held_cart()))
    original=snapshot()
    def probe(name):
        if name=="read":
            ep.absorb(page)
            assert all(item["item_id"] in ep.full for item in page)
        elif name=="schema":
            assert isinstance(ep.labels(),set)
        else:
            assert not ep.purchase_hold()
    def results():
        assert snapshot()==original and not ep.msg_used and not ep.cost and not ep.buys
        return ep.full, ep.seen_order, ep.rows_rev, ep.labels(), ep.held_cart(), ep.step
    return agent[0], probe, results


def main(trial):
    base=S["FROZEN"]
    assert S["reserve"](S["source"](),"d")[0]==trial.read_text()
    agents=[setup(p) for p in (base,trial)]
    report={}
    for key in ("schema","checkout","read"):
        for _,act,_ in agents:
            for i in range(5):
                act(key)
        timings=[[],[]]
        for j in range(101):
            for i in (j%2,1-j%2):
                start=time.process_time_ns()
                agents[i][1](key)
                timings[i].append(time.process_time_ns()-start)
        measurements=[]
        for i,(_,act,test) in enumerate(agents):
            tracemalloc.start()
            for _ in range(3):
                act(key)
            peak=tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            measurements.append(dict(median_us=round(median(timings[i])/1000,2),
                                     p95_us=round(sorted(timings[i])[95]/1000,2),peak_traced_bytes=peak))
        module=agents[1][0]
        original=module._is_dict
        calls=0
        def count(value):
            nonlocal calls
            calls+=1
            return original(value)
        module._is_dict=count
        try:
            for _,act,test in agents:
                act(key)
        finally:
            module._is_dict=original
        assert calls>0
        assert agents[0][2]()==agents[1][2]()
        report[key]=dict(helper_calls=calls,frozen=measurements[0],trial=measurements[1])
    return dict(control=S["PIN"],trial=sha256(trial.read_bytes()).hexdigest(),python=sys.version.split()[0],
                method="101 alternating warmed process CPU samples per arm. Three calls traced separately. "
                "Repeated ingestion of the same 128 products, enum discovery and checkout. Identical state and no dispatch. "
                "Helper counts use another pass. Host timings do not predict live deadlines.",measurements=report)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
