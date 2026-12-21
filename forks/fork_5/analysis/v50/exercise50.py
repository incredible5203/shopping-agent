"""Run the historical suite on the physical candidate and check the v49 control."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import tempfile
import traceback
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build50 as b

PATHS = ("paths36", "paths37", "paths38")


def driver(raw):
    directory = b.HERE.parent / "v50-plan"
    sys.path.insert(0, str(directory))
    # The old planning module checks the two v49 working copies during import.
    # Give it the numbered source at those paths, then restore the real tree.
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        (root / "dist").mkdir()
        old = b.prior.source("agent_v49.py")
        for path in b.prior.SOURCES:
            (root / path).write_text(old)
        with patch.object(b.prior, "FORK", root):
            import trial50
    assert trial50.BASE == old and trial50.rel is b.prior
    with patch.object(sys, "argv", ["legacy", b.FINAL]), patch.object(trial50, "trial", lambda a: raw):
        import legacy50
    assert Path(legacy50.__file__) == directory / "legacy50.py"
    assert legacy50.src == legacy50.live.src == raw and legacy50.ARM == b.FINAL
    return legacy50


def observe(k, cache=None):
    import legacy50
    rel = legacy50.live.rel
    if k == "history":
        from legacy50tail import continuation
        rows = rel.normalize(rel.test(legacy50.src, k))
        if cache:
            (cache / "nested-raw.json").write_text(json.dumps(rows,sort_keys=True))
        return None, [rows, continuation(legacy50.src)]
    check = rel.test
    seen = []

    def watch(code, group):
        d = check(code, group)
        assert code == legacy50.src and group == k
        seen.append(d)
        return d

    with patch.object(rel, "test", watch):
        result = legacy50.test(k)
    capture = k in PATHS or (k not in ("history", "compare") and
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
        from legacy50tail import historical
        marker, sample = data["history"]
        assert marker is None
        data["history"] = [historical(*sample,raw), None]
    groups = {k: record for k, (record, _) in data.items()}
    if not keys:
        from legacy50checks import check
        from legacy50delta import CHANGES, verify
        for k in CHANGES:
            rows = data[k][1]
            facts = verify(k, suite.live.rel.expected(k), rows)
            groups[k]['review'] = json.loads(json.dumps(facts))
        check(groups, {k: rows for k, (_, rows) in data.items() if rows is not None})
    return groups


def expected():
    from legacy50checks import check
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
    if not a.keys:
        prefix = "agent" if a.name == "agent.py" else "dist"
        b.write(prefix + "-tests.json", dict(sha256=b.SHA, source=a.name, groups=groups))
        print(a.name, "verified", len(groups), flush=True)
