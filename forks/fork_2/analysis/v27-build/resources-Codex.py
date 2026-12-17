"""Measure real checkout checks in memory, including the path that scans shopper text."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import time
import tracemalloc
from statistics import median

HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
PINS=json.loads((HERE/"source-Codex.json").read_bytes())


def sample(ep, store, held):
    def state():
        return ep.step, ep.msg_used, ep.cost, ep.buys, len(store.calls), dict(ep.held_cart())
    baseline=state()
    for _ in range(3):
        assert bool(ep.purchase_hold())==held
    times=[]
    for _ in range(31):
        begin=time.process_time_ns()
        actual=ep.purchase_hold()
        times.append(time.process_time_ns()-begin)
        assert bool(actual)==held
    tracemalloc.start()
    try:
        for _ in range(3):
            assert bool(ep.purchase_hold())==held
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert state()==baseline and not ep.msg_used and not ep.cost and not ep.buys
    return dict(held=held,cpu_us=round(median(times)/1000,1),peak_cpu_us=round(max(times)/1000,1),
                peak_traced_bytes=peak,characters=len(ep.request)+sum(map(len,ep.shopper_words)))


def probe(path,pin):
    assert sha256(path.read_bytes()).hexdigest()==pin
    agent=D["F"]["load"](str(path))
    results={}
    for name,value in (("normal","±8 V"),("insufficient","±8 mV")):
        ep,store=D["setup"](agent,"Buy one cardigan. The sensor must cover up to ±6 V.",[],[],limit=0)
        ident=D["BROWN"]
        assert ep.run_cart({ident:1},[],1)
        ep.items[0].musts=["measurement range: up to ±6 V"]
        ep.full[ident]["attributes"]={"measurement range":value,"size":"small"}
        ep.rows_rev+=1
        for n in (1,24,192):
            ep.shopper_words=["The label says “Always check the size.” I like the current color. "*n]*4
            results[name+" "+str(n)]=sample(ep,store,pin==PINS["trials"]["actual"]["sha256"] and name=="insufficient")
    return dict(sha256=pin,samples=results)


if __name__=="__main__":
    print(json.dumps(dict(method="31 warmed process CPU samples per checkout check, then three calls under tracemalloc. "
        "The four history entries are synthetic. No network, message or purchase was dispatched. "
        "Host-specific measurements do not predict live wall time.",python=sys.version.split()[0],
        frozen=probe(HERE.parents[1]/"agent_v26.py",PINS["control"]["sha256"]),
        working=probe(Path(sys.argv[1]),PINS["trials"]["actual"]["sha256"])),indent=2))
