"""Replay both physical files through the v50 harness and independently verify each v51 change."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v50")]
import panels50 as previous
from pin51 import ROOT, SHA, SOURCES, approved, source

digests = previous.digests


def baseline():
    old = previous.expected()
    assert len(old) == 91 and sum(map(len, old.values())) == 35730
    groups = digests(old)
    for side in ("agent", "dist"):
        saved = json.loads((previous.HERE / (side + "-panels.json")).read_bytes())
        assert saved["sha256"] == previous.SHA and groups == saved["groups"]
    return old


def expected():
    from suite51 import compare
    return compare(baseline())[0]


def replay(name, directory, cache=None, record_only=False, workers=4):
    # Reuse the frozen runner, including separate workers for incompatible
    # simulator generations. Only the candidate and the two comparisons change.
    assert name in SOURCES[:2]
    raw = source(name)
    assert raw == approved()
    control = baseline()
    assert previous.SHA != SHA
    def target():
        from suite51 import compare
        return compare(control)[0]
    with patch.multiple(previous, SHA=SHA, source=source, approved=lambda: raw,
                        baseline=lambda: control, expected=target):
        return previous.replay(name, directory, cache, record_only, workers)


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
        print(args.name, len(data), sum(x["records"] for x in data.values()), "verified", flush=True)
