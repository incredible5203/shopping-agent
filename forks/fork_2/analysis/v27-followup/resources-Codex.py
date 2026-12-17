"""Local CPU and traced allocation sample. Timings depend on the interpreter and host."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import median
import sys
import time
import tracemalloc

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "arms-Codex.json").read_bytes())
D = runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
BASE = HERE.parents[1] / "agent_v26.py"


def sample(check):
    for _ in range(3):
        assert not check()
    timings=[]
    for _ in range(31):
        before=time.process_time_ns()
        assert not check()
        timings.append(time.process_time_ns()-before)
    tracemalloc.start()
    try:
        for _ in range(3):
            assert not check()
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return dict(cpu_us=round(median(timings)/1000,1), max_cpu_us=round(max(timings)/1000,1),
                peak_traced_bytes=peak)


def probe(source, pin):
    assert sha256(source.read_bytes()).hexdigest()==pin
    agent = D["F"]["load"](str(source))
    tests={}
    for name,length in (("normal",1),("repeated history",24),("stress",192)):
        ep,store=D["setup"](agent,"Buy one cardigan.",[],[],limit=0)
        ident=D["BROWN"]
        assert ep.run_cart({ident:1},[],1)
        ep.items[0].musts=["measurement range: up to +/- 6 V"]
        ep.full[ident]["attributes"]={"measurement range":"±8 V"}
        ep.rows_rev+=1
        # CPU input only. These repetitions are not delivered contacts.
        ep.shopper_words=['The label says “Always check the size.” I like the current color. '*length]*4
        def state():
            return (ep.step, ep.msg_used, ep.buys, ep.cost, len(store.calls), dict(ep.held_cart()))
        baseline = state()
        tests[name]=dict(characters=sum(map(len,ep.shopper_words))+len(ep.request),
                         refusal=sample(ep.refusal_stands), checkout=sample(ep.purchase_hold))
        assert state()==baseline and not ep.msg_used and not ep.buys and not ep.cost
    return dict(sha256=pin, measurements=tests)


if __name__=="__main__":
    work=Path(sys.argv[1])
    print(json.dumps(dict(method="31 warmed local process CPU samples per method. Peak Python allocations "
        "over three additional calls. Each repeated text is synthetic. No inference, contact or checkout. "
        "Checkout includes refusal. Timing and allocation figures vary across hosts.",
        python=sys.version.split()[0], frozen=probe(BASE,PINS["control"]["sha256"]),
        last=probe(work/"last.py",PINS["arms"]["last"]["sha256"]),
        guarded=probe(work/"guarded.py",PINS["arms"]["guarded"]["sha256"]),
        quoted=probe(work/"quoted.py",PINS["arms"]["quoted"]["sha256"])),indent=2))
