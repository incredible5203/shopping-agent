"""Replay both physical files against the frozen v49 control and the reviewed v50 differences."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import argparse
import json
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v49"), str(HERE.parent / "v48")]
from pin50 import ROOT, SHA, SOURCES, approved, source
import panels49 as frozen

digests = frozen.digests


def baseline():
    old = frozen.expected()
    assert len(old) == 91 and sum(map(len, old.values())) == 35730
    for side in ("agent", "dist"):
        saved = frozen.read(side + "-panels.json")
        assert saved["sha256"] == frozen.SHA and digests(old) == saved["groups"]
    return old


def expected():
    from suite50 import apply
    return apply(baseline())


def family(key):
    if key.startswith("study/"):
        return "study"
    if key == "basket/dispatch":
        return "shopper"
    return "catalog" if key.startswith("basket/") else "prior"


def run(key):
    # JSON-normalize stub tuples and attribute maps just as in v49.
    begin = time.monotonic()
    value = json.loads(json.dumps(frozen.panel(key)))
    return value, round(time.monotonic() - begin, 2)


def replay(name, directory, cache=None, record_only=False, workers=4):
    assert name in SOURCES[:2] and workers > 0
    code = source(name)
    assert code == approved()
    frozen.init(code, directory)
    control = baseline()
    rows, errors = {}, []
    if cache:
        cache = cache / SHA / name.replace("/", "_")
        cache.mkdir(exist_ok=True, parents=True)
        for key in control:
            path = cache / (key.replace("/", "_") + ".json")
            if path.exists():
                rows[key] = json.loads(path.read_bytes())
                assert len(rows[key]) == len(control[key])
        print(name, "resumed", len(rows), flush=True)
    else:
        assert not record_only
    # The different generations use incompatible harness bindings. Fork new
    # workers for each family and initialize the oldest drivers last.
    for mode in ("catalog", "shopper", "study", "prior"):
        todo = [k for k in control if k not in rows and family(k) == mode]
        if not todo:
            continue
        if mode == "prior":
            frozen.old.old.init(code, directory)
        with ProcessPoolExecutor(min(workers, len(todo))) as pool:
            jobs = {pool.submit(run, k): k for k in sorted(todo, key=lambda x: -len(control[x]))}
            for job in as_completed(jobs):
                key = jobs[job]
                try:
                    current, seconds = job.result()
                    assert len(current) == len(control[key])
                    if cache:
                        path = cache / (key.replace("/", "_") + ".json")
                        path.with_suffix(".tmp").write_text(json.dumps(current))
                        path.with_suffix(".tmp").replace(path)
                    rows[key] = current
                    print(name, key, len(current), "identical" if current == control[key] else "changed",
                          seconds, flush=True)
                except Exception:
                    errors.append(key)
                    print(name, key, "failed", traceback.format_exc(), flush=True)
    assert not errors, errors
    assert rows.keys() == control.keys() and source(name) == code
    if record_only:
        print(name, "raw evidence only", sorted(k for k in rows if rows[k] != control[k]), flush=True)
        return
    want = expected()
    assert rows == want, sorted(k for k in rows if rows[k] != want[k])
    return digests(rows)


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", choices=SOURCES[:2])
    p.add_argument("lab", type=Path)
    p.add_argument("cache", type=Path, nargs="?")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--record-only", action="store_true")
    args = p.parse_args()
    data = replay(args.name, args.lab.resolve(), args.cache, args.record_only, args.workers)
    if not args.record_only:
        out = HERE / (("agent" if args.name == "agent.py" else "dist") + "-panels.json")
        row = dict(sha256=SHA, source=args.name, groups=data)
        out.write_text(json.dumps(row, indent=1, sort_keys=True) + "\n")
        print(args.name, len(data), sum(x["records"] for x in data.values()), "verified")
