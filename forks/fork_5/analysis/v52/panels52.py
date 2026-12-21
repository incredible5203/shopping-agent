"""Replay both physical programs against all 35,730 rows of the frozen v51 comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v51")]
import panels51 as previous
from pin52 import ROOT, SHA, SOURCES, approved, source

digests = previous.digests
CONTROL = "4d92141b2fc7584efca35e3ba73e8b6bcea7582688fc2cdc80f0a06e1076a85b"


def expected():
    old = previous.expected()
    assert len(old) == 91 and sum(map(len, old.values())) == 35730
    groups = digests(old)
    assert hashlib.sha256(json.dumps(groups, sort_keys=True).encode()).hexdigest() == CONTROL
    for side, name in zip(("agent", "dist"), SOURCES[:2], strict=True):
        saved = json.loads((previous.HERE / (side + "-panels.json")).read_bytes())
        assert saved == dict(sha256=previous.SHA, source=name, groups=groups)
    return old


def replay(name, directory, cache=None, workers=4):
    assert name in SOURCES[:2] and previous.SHA != SHA
    raw = source(name)
    assert raw == approved()
    control = expected()
    # Use the same family-specific subprocesses as v50, with the frozen
    # v51 records as both the reference and the full expected results.
    runner = previous.previous
    with patch.multiple(runner, SHA=SHA, source=source, approved=lambda: raw,
                        baseline=lambda: control, expected=lambda: control):
        rows = runner.replay(name, directory, cache, workers=workers)
    assert rows == digests(control) and source(name) == raw
    return rows


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", choices=SOURCES[:2])
    p.add_argument("lab", type=Path)
    p.add_argument("cache", type=Path, nargs="?")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    data = replay(args.name, args.lab.resolve(), args.cache, args.workers)
    out = HERE / (("agent" if args.name == "agent.py" else "dist") + "-panels.json")
    row = dict(sha256=SHA, source=args.name, groups=data)
    out.write_text(json.dumps(row, indent=1, sort_keys=True) + "\n")
    print(args.name, len(data), sum(x["records"] for x in data.values()), "verified", flush=True)
