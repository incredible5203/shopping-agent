"""Replay each history independently and stop at the first changed model or store input."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE.parent / "v26-build/arms-Codex.py"))
R = A["R"]
read, digest, sha = R["JUDGE"].read, R["digest"], R["LIB"]["digest"]
REPORT = read(HERE.parent / "v26-paid/results-Codex.json")
R["PLAN"]["HISTORY"] = REPORT["cells"]
ARMS = read(HERE / "space-Codex.json")
BASE = HERE.parents[1] / "agent_v26.py"
ALL = ("numbers", "shapes", "combined", "isolation", "blank_numeric", "reserve", "copied_cache", "selected")


def run(job):
    work, version, root, name, offset, partitions = job
    assert sha(BASE) == ARMS["control"]["sha256"]
    paths = {k:work/(k+".py") for k in (*ALL, "cache", "trace", "copied_only")}
    assert all(sha(p) == ARMS["arms"][k]["sha256"] for k, p in paths.items())
    items = []
    for j,(path,ep,disk,rows) in enumerate(R["records"](version,root,name)):
        if j % partitions != offset:
            continue
        for provider in (False, True):
            native = R["replay"](path,ep,disk,rows,provider)
            if native["summary"]["exact"]:
                break
        assert native["summary"]["exact"], (name,version,ep["task"])
        def trial(source):
            return A["checked"](source,ep,disk,rows,provider,native,"cleanup")
        baseline = native if version == "v26" else trial(BASE)
        bc = baseline["summary"]
        a = baseline["agent"]
        # These two subsets can run only after an admitted comparison. Test them
        # on every basket, even when the preview never reads a row.
        labels = list(ALL)
        if len(ep["task"].split("+"))>1:
            labels += ["cache", "trace", "copied_only"]
        tag = ep["task"]
        meta = dict(cell=name, task=tag, credited=bool(ep["verdict"]["correct"]), clock=provider,
                    exact=bc["exact"], matched=bc["matched"], common_actions=bc["store_prefix"],
                    calls=len(rows), actions=len(disk["calls"]), end=bc["end"],
                    contact_count=len(disk["messages"]), repeated_checkout=sum(
                        c["name"]=="submit_purchase" for c in disk["canonical_calls"])>1,
                    preview=bool(a.gap_checked), fingerprint=baseline["fingerprint"], arms=labels, differences={})
        for label in labels:
            tested = trial(paths[label])
            if tested["fingerprint"] != baseline["fingerprint"]:
                meta["differences"][label] = A["compare"](baseline,tested,rows)
        items.append(meta)
    return version,items


def summarize(rows):
    rows.sort(key=lambda t:(t["cell"],t["task"]))
    assert len(rows)==len({(r["cell"],r["task"]) for r in rows})==74
    by = {}
    for key in REPORT["cells"]:
        cases = [r for r in rows if r["cell"]==key]
        by[key] = dict(count=len(cases), credited=sum(r["credited"] for r in cases),
                       valid_through_end=sum(r["exact"] for r in cases),
                       credited_through_end=sum(r["credited"] and r["exact"] for r in cases),
                       changed={label:[r["task"] for r in cases if label in r["differences"]]
                                for label in ALL if any(label in r["differences"] for r in cases)})
    result = dict(native_exact=len(rows), provider_clock=sum(r["clock"] for r in rows),
                  v26_exact=sum(r["exact"] for r in rows), credited=sum(r["credited"] for r in rows),
                  credited_exact=sum(r["credited"] and r["exact"] for r in rows),
                  requests=sum(r["calls"] for r in rows), matched=sum(r["matched"] for r in rows),
                  actions=sum(r["actions"] for r in rows), matched_actions=sum(r["common_actions"] for r in rows),
                  contacts=sum(r["contact_count"] for r in rows if r["exact"]),
                  repeat_checkout_wins=sum(r["exact"] and r["repeated_checkout"] and r["credited"] for r in rows),
                  arms_tested=Counter(a for r in rows for a in r["arms"]),
                  differences=Counter(k for r in rows for k in r["differences"]),
                  cells=by, sample_digest=digest(rows))
    result["exceptions_or_previews"] = [{k:v for k,v in r.items() if k not in ("arms","fingerprint")}
                                         for r in rows if r["preview"] or r["differences"] or not r["exact"]]
    return result


def main(work,*roots):
    versions = ("v24","v25","v26")
    jobs = []
    for version,root in zip(versions,roots,strict=True):
        for name in REPORT["cells"]:
            parts = 4 if name in ("smoke-single","AE") else 1
            jobs.extend((work,version,root,name,n,parts) for n in range(parts))
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=8) as pool:
        for version, cases in pool.map(run, jobs):
            grouped[version].extend(cases)
    return dict(control=ARMS["control"], trials=ARMS["arms"],
                results={version:summarize(grouped[version]) for version in versions})


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])), indent=2))
