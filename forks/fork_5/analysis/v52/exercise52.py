"""Replay v52 through all 243 pinned groups on the requested physical source."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v50")]
import build52 as b
import exercise50 as prev
import legacy50delta as delta

PATHS = ("paths36", "paths37", "paths38")


def driver(raw):
    # The archived driver binds an injected source during import only.
    with patch.object(prev.b, "FINAL", b.FINAL):
        suite = prev.driver(raw)
    assert suite.ARM == b.FINAL and suite.src == suite.live.src == raw
    return suite


def compare(suite):
    comp = suite.live.rel.t.c.language.base.plan.compare10
    control = b.prior.source("agent_v51.py")
    # Keep the historical peer sample (from v50) fixed while advancing
    # the candidate baseline to v51. The live comparison is run separately.
    sample = b.prior.prior
    assert b.predecessor()["sha256"] == b.prior.SHA
    with patch.object(comp.t, "trial", lambda a: suite.src), patch.object(comp, "FINAL", b.FINAL), \
         patch.object(comp.o, "pin", b.predecessor), patch.object(comp.o, "SOURCE", control.encode()), \
         patch.object(comp.o, "SHA", sample.SHA), patch.object(comp.o, "read", lambda _: sample.read("audit.json")):
        return comp.compare()


def observe(k, cache=None):
    import legacy50 as suite
    rel = suite.live.rel
    if k == "compare":
        return compare(suite), None
    if k == "history":
        from legacy52tail import continuation
        rows = rel.normalize(rel.test(suite.src, k))
        if cache:
            (cache / "nested-raw.json").write_text(json.dumps(rows, sort_keys=True))
        return None, [rows, continuation(suite.src)]
    check = rel.test
    seen = []

    def watch(code, group):
        d = check(code, group)
        assert code == suite.src and group == k
        seen.append(d)
        return d

    with patch.object(rel, "test", watch):
        result = suite.test(k)
    capture = k in PATHS or k in delta.CHANGES or (
        result != b.prior.read("agent-tests.json")["groups"][k] and not result.get("normalized"))
    return result, rel.normalize(seen[0]) if capture and seen else None


def run(name, keys=None, checkpoint=None, workers=4):
    assert __debug__ and Path.cwd() == b.ROOT
    raw = b.source(name)
    assert raw == b.approved()
    suite = driver(raw)
    order = suite.live.rel.order() + list(suite.live.rel.EXTRA)
    assert len(set(order)) == len(order) == 243
    assert set(order) == b.prior.read("agent-tests.json")["groups"].keys()
    for pos, k in enumerate(("review38", "judgment37", "paths36", "paths37",
                             "earlier", "traces", "probes", "joined", "shops"), 2):
        order.insert(pos, order.pop(order.index(k)))
    if keys:
        assert set(keys) <= set(order)
        order = keys
    cache = checkpoint / b.SHA / name.replace("/", "_") if checkpoint else None
    data = {}
    if cache:
        cache.mkdir(exist_ok=True, parents=True)
        for k in order:
            path = cache / (k + ".json")
            if path.exists():
                data[k] = json.loads(path.read_bytes())
    print(name, "starting", len(order) - len(data), "groups", flush=True)
    failures = []
    with ProcessPoolExecutor(workers) as pool:
        jobs = {pool.submit(observe, k, cache): k for k in order if k not in data}
        for future in as_completed(jobs):
            k = jobs[future]
            try:
                result, rows = future.result()
            except Exception:
                failures.append(k)
                traceback.print_exc()
                print(name, k, "exception", flush=True)
                continue
            data[k] = json.loads(json.dumps([result, rows]))
            if cache:
                path = cache / (k + ".json")
                path.with_suffix(".tmp").write_text(json.dumps(data[k]))
                path.with_suffix(".tmp").replace(path)
            print(name, k, "checked", len(data), flush=True)
    assert not failures, failures
    assert b.source(name) == raw and set(data) == set(order)
    if "history" in data:
        from legacy52tail import historical
        marker, sample = data["history"]
        assert marker is None
        data["history"] = [historical(*sample,raw), None]
    groups = {k: record for k, (record, _) in data.items()}
    if not keys:
        from legacy52checks import check
        for k in delta.CHANGES:
            rows = data[k][1]
            facts = delta.verify(k, suite.live.rel.expected(k), rows)
            groups[k]['review'] = json.loads(json.dumps(facts))
        check(groups, {k: rows for k, (_, rows) in data.items() if rows is not None})
    return groups


def expected():
    from legacy52checks import check
    record = b.read("agent-tests.json")
    assert record["source"] == "agent.py" and record["sha256"] == b.SHA
    check(record["groups"])
    return record["groups"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=b.SOURCES[:2])
    parser.add_argument("keys", nargs="*")
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    a = parser.parse_args()
    groups = run(a.name, a.keys, a.checkpoint, a.workers)
    if "compare" in a.keys:
        from legacy52checks import comparison
        comparison(groups["compare"])
        print(a.name, "frozen comparison", groups["compare"], flush=True)
    if not a.keys:
        prefix = "agent" if a.name == "agent.py" else "dist"
        b.write(prefix + "-tests.json", dict(sha256=b.SHA, source=a.name, groups=groups))
        print(a.name, "verified", len(groups), flush=True)
