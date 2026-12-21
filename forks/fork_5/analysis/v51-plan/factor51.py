"""Isolate both correction rules on all base schedules and cross-check combined source."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import tempfile
import sys
import io
import csv

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dialogue51 as d
from transfer51 import b, trial


def collect(job):
    lab,arm = job
    assert b.source("agent_v50.py") == b.approved() == b.source("agent.py") == b.source("dist/agent.py")
    s,_ = d.bootstrap(lab)
    h = s.shop.f.t.h
    result = []
    with tempfile.TemporaryDirectory() as w:
        path = Path(w)/"candidate.py"
        code = trial(arm)
        if arm == "B":
            path = b.FORK/"agent_v50.py"
            assert path.read_text() == code
        else:
            path.write_text(code)
        print(arm, len(code.encode()), b.digest(code.encode()), flush=True)
        m = h.load_agent(path,h.Clock(),None)
        for key,z in d.cases(s):
            result.append(d.replay(s,m,arm,"base",key,z))
    print(arm,len(result),sum(r["grade"] for r in result),flush=True)
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [r for a in pool.map(collect, [(Path(sys.argv[1]).resolve(),arm)
                  for arm in ("B","E","F","MEF")]) for r in a]
    s = io.StringIO()
    out = csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    with (HERE/"dialogue.csv").open() as f:
        baseline = {(r["arm"],r["key"]):r for r in csv.DictReader(f) if r["policy"]=="base"}
    for r in csv.DictReader(io.StringIO(s.getvalue())):
        if r["arm"] in ("B","MEF"):
            arm = "B" if r["arm"]=="B" else "EF"
            assert dict(r,arm=arm)==baseline[arm,r["key"]],r
    path = HERE/"factor.csv"
    if "--record" in sys.argv:
        path.write_text(s.getvalue())
    assert path.read_text() == s.getvalue()
