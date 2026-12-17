"""Stop on the first new shop history or model request. No transcript splicing."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE.parent/"v27-plan/replay-Codex.py"))
R,A,BASE,REPORT,sha = [P[n] for n in ("R","A","BASE","REPORT","sha")]
PINS = json.loads((HERE / "arms-Codex.json").read_bytes())
NAMES = ("reserve","payment","lower","final","questions","with_question","joint")
if __name__=="__main__" and "--checkout" in sys.argv:
    sys.argv.remove("--checkout")
    NAMES = ("last","selected","also_question")
if __name__=="__main__" and "--revised" in sys.argv:
    sys.argv.remove("--revised")
    NAMES = ("revised","guarded")
if __name__=="__main__" and "--quotes" in sys.argv:
    sys.argv.remove("--quotes")
    NAMES = ("quoted_only","quoted")


def run(job):
    work, version, root, name, offset, parts = job
    assert sha(BASE)==PINS["control"]["sha256"]
    paths = {k:work/(k+".py") for k in NAMES}
    assert all(sha(p)==PINS["arms"][k]["sha256"] for k,p in paths.items())
    items = []
    for j,(path,ep,disk,rows) in enumerate(R["records"](version,root,name)):
        if j%parts!=offset:
            continue
        for provider in (False, True):
            native = R["replay"](path,ep,disk,rows,provider)
            if native["summary"]["exact"]:
                break
        assert native["summary"]["exact"], (name,version,ep["task"])
        def trial(source):
            return A["checked"](source,ep,disk,rows,provider,native,"cleanup")
        base = native if version=="v26" else trial(BASE)
        bc = base["summary"]
        changes = {}
        for label,source in paths.items():
            tested = trial(source)
            if tested["fingerprint"] != base["fingerprint"]:
                delta = A["compare"](base,tested,rows)
                delta["first_different_actions"]=[a["name"] if a else None for a in delta["first_different_actions"]]
                changes[label] = delta
        items.append(dict(cell=name, task=ep["task"], credited=bool(ep["verdict"]["correct"]),
            provider=provider, baseline=bc, requests=len(rows), actions=len(disk["calls"]),
            attempts=sum(c["name"]=="submit_purchase" for c in disk["canonical_calls"]),
            fingerprint=base["fingerprint"], differences=changes))
    return version,items


def summarize(rows):
    rows.sort(key=lambda t:(t["cell"],t["task"]))
    assert len(rows)==len({(r["cell"],r["task"]) for r in rows})==74
    exact = [r for r in rows if r["baseline"]["exact"]]
    cells = {}
    for key in REPORT["cells"]:
        cases = [r for r in rows if r["cell"]==key]
        cells[key] = dict(count=len(cases), wins=sum(r["credited"] for r in cases),
            exact=sum(r["baseline"]["exact"] for r in cases),
            changed={k:[r["task"] for r in cases if k in r["differences"]]
                     for k in NAMES if any(k in r["differences"] for r in cases)})
    return dict(native=len(rows), through_end=len(exact), wins=sum(r["credited"] for r in rows),
        wins_through_end=sum(r["credited"] for r in exact),
        repeat_checkout_wins=sum(r["credited"] and r["attempts"]>1 for r in exact),
        matched_requests=sum(r["baseline"]["matched"] for r in rows),
        matched_actions=sum(r["baseline"]["store_prefix"] for r in rows),
        contacts_through_end=sum(r["baseline"]["end"]["contacts"] for r in exact),
        differences={k:sum(k in r["differences"] for r in rows) for k in NAMES},
        changes_to_wins={k:sum(k in r["differences"] and r["credited"] for r in rows) for k in NAMES},
        cells=cells, digest=R["digest"](rows), exceptions=[r for r in rows
                        if r["differences"] or not r["baseline"]["exact"]])


def main(work,*roots):
    versions = ("v24","v25","v26")
    jobs = []
    for version,root in zip(versions,roots,strict=True):
        for name in REPORT["cells"]:
            parts = 4 if name in ("smoke-single","AE") else 1
            jobs.extend((work,version,root,name,i,parts) for i in range(parts))
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=min(9,len(NAMES)+2)) as pool:
        for version,cases in pool.map(run,jobs):
            grouped[version].extend(cases)
    return dict(control=PINS["control"], trials={n:PINS["arms"][n] for n in NAMES},
                results={version:summarize(grouped[version]) for version in versions})


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])), indent=2))
