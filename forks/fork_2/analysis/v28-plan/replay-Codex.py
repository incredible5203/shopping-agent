"""Stop each recorded transcript at a changed request, tool action, observation or shopper state."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/"source-Codex.py"))
I = runpy.run_path(str(HERE.parent/"v27-paid/impact-Codex.py"))
B = runpy.run_path(str(HERE.parent/"v27-build/replay-Codex.py"))
R = I["R"]
read, sha = I["read"], I["sha"]
HISTORY = read(HERE.parent/"v27-paid/results-Codex.json")["cells"]
R["PLAN"]["HISTORY"] = HISTORY
VERSION = ("v24", "v25", "v26", "v27")


def group(job):
    version, root, name, offset, parts, sources = job
    assert sha(M["FROZEN"]) == M["PIN"]
    for path, pin in sources.values():
        assert sha(path) == pin
    out = []
    for i, (native, ep, disk, rows) in enumerate(R["records"](version,root,name)):
        if i % parts != offset:
            continue
        rows.sort(key=lambda r:r["call"])
        assert len(rows)==ep["inference_calls"] and all(
            r["call"]==j and r["status"]==200 and r["response"]["usage"]["cost"]==r["cost"]
            and r["cost_reported"] for j,r in enumerate(rows,1))
        for clock in (False, True):
            original = R["replay"](native,ep,disk,rows,clock)
            if original["summary"]["exact"]:
                break
        assert original["summary"]["exact"], (version,name,ep["task"])
        native_metrics = B["effects"](original,ep,disk,rows)
        def run(path):
            result = I["trace"](path,ep,disk,rows,clock,original["states"])
            result.pop("states",None)
            if result["exact"]:
                assert result["matched"]==len(rows) and result["prefix"]==len(disk["calls"])
            return result
        base = run(M["FROZEN"])
        changes = {}
        for label,(path,_) in sources.items():
            result = run(path)
            if result != base:
                changes[label] = result
        out.append(dict(cell=name,task=ep["task"],win=bool(ep["verdict"]["correct"]),provider_clock=clock,
                        original=native_metrics,control=base,changes=changes))
    return version,out


def stats(records, label):
    def result(r):
        return r["changes"].get(label,r["control"])
    done = [r for r in records if result(r)["exact"]]
    return dict(cases=len(records),complete=len(done),wins=sum(r["win"] for r in done),
                repeated_wins=sum(r["win"] and r["original"]["attempts"]>1 for r in done),
                requests=sum(result(r)["matched"] for r in records),actions=sum(result(r)["prefix"] for r in records),
                changed=sum(label in r["changes"] for r in records),
                changed_wins=sum(label in r["changes"] and r["win"] for r in records),
                contacts=sum(r["original"]["contacts"] for r in done),
                charges_cents=sum(r["original"]["charged"] for r in done),
                ordered_positions=sum(len(r["original"]["ordered"]) for r in done),
                credited_positions=sum(len(r["original"]["credited"]) for r in done),
                orders=sum(r["original"]["orders"] for r in done),declines=sum(r["original"]["declines"] for r in done),
                complete_usd=str(sum(Decimal(r["original"]["usd"]) for r in done)))


def main(work, labels, archives, workers):
    sources = {k:(work/(k+".py"),sha(work/(k+".py"))) for k in labels}
    jobs = []
    for root in archives:
        version = root.parent.name.split("-")[1]
        assert version in VERSION
        for name in HISTORY:
            parts = 5 if name in ("AE","smoke-single") else 2
            jobs.extend((version,root,name,i,parts,sources) for i in range(parts))
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for version, rows in pool.map(group,jobs):
            grouped[version].extend(rows)
            if len(grouped[version]) == 74:
                print(version,"completed",file=sys.stderr,flush=True)
    results = {}
    for version, rows in grouped.items():
        rows.sort(key=lambda r:(r["cell"],r["task"]))
        assert len(rows)==len({(r["cell"],r["task"]) for r in rows})==74
        assert sum(r["win"] for r in rows)==sum(s[version]["exact"] for s in HISTORY.values())
        stats_by_arm = {label:stats(rows,label) for label in ["control", *labels]}
        assert stats_by_arm["control"]["wins"] == sum(r["win"] for r in rows)
        results[version] = dict(totals=stats_by_arm,
            groups={k:{label:stats([r for r in rows if r["cell"]==k],label)
                       for label in ["control",*labels]} for k in HISTORY},
            exceptions=[r for r in rows if not r["control"]["exact"] or r["changes"]],
            rows_sha256=R["digest"](rows))
    assert all(sha(p)==pin for p,pin in sources.values())
    return dict(control=M["PIN"],trials={k:v[1] for k,v in sources.items()},results=results,
                interpretation="A matching complete path inherits its recorded verdict. Changed continuations are unknown. "
                "Contacts, orders, positions, cents and historical model charges count complete paths only. "
                "Requests and actions count matching prefixes. Changes include diagnostic differences.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2].split(","),list(map(Path,sys.argv[4:])),int(sys.argv[3])),indent=2))
