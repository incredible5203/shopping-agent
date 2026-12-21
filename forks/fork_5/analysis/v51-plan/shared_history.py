"""Preserve the partial comparison that stopped the first corrected release."""
import argparse
import json
import lzma
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_final as final
from shared_final import pin, c, s

REVISION = "f3145db1578e2b73b54ad640070778b57c5df90c"
SOURCES = {
    "B": "d9886d913a705862ba8dc97675af4be63435f727ea8e2cdc1808b788fea97caf",
    "M": "2ec268e8f70a5d09a29ac5c2fdb12aaf6d333373b5a6b4860a54f7768785947e",
    "MH": "515f15fa061b194632498492f6b75ba7bc01de6bb05afd5522f681e9f40f13fe",
}
JOBS = "guards-B guards-M guards-MH holdout-B holdout-M inspect-B inspect-M legacy-B legacy-MH".split()
PACK = s.HERE / "shared_stopped.json.xz"


def check(data):
    assert set(data) == set(JOBS)
    for k, rec in data.items():
        assert rec["sha256"] == SOURCES[k.split("-")[1]]
    rows = []
    for arm in ("B", "MH"):
        x = data["legacy-" + arm]["data"]
        assert len(x) == 144
        for limit in ("10", "30"):
            for t in (0, 1, 2):
                v = {k: r for k, r in x.items() if k.startswith(limit + "/") and r["template"] == t}
                row = c.stats(arm, f"legacy{limit}/template{t}", v, data["legacy-B"]["data"])
                assert row["n"] == 24
                assert row["passes"] == 24 * (limit == "30" and (arm == "B" or t != 2))
                assert row["wrong_orders"] == 24 * (limit == "10" and arm == "B")
                rows.append(row)
    guards = {arm: c.guard_counts(data["guards-" + arm]["data"]) for arm in SOURCES}
    assert [guards[a]["terminal_sends"] for a in SOURCES] == [42, 0, 0]
    assert [guards[a]["request_legacy_hold"] for a in SOURCES] == [14, 14, 0]
    assert [guards[a]["request_legacy_other"] for a in SOURCES] == [4, 4, 2]
    assert [guards[a]["reply_legacy_hold"] for a in SOURCES] == [3, 3, 0]
    return rows, guards


def run(w, lab):
    raw = subprocess.check_output(["git", "show", f"{REVISION}:forks/fork_5/agent.py"])
    assert pin.digest(raw) == SOURCES["B"] and len(raw) == 898046
    with patch.object(final, "BASE", raw.decode()):
        assert {k: pin.digest(final.trial(k).encode()) for k in SOURCES} == SOURCES
        if lab:
            assert w
            final.collect(lab.resolve(), w, JOBS)
    if w:
        data = {n: json.loads((w / (n + ".json")).read_bytes()) for n in JOBS}
        packed = lzma.compress(c.encode(data))
    else:
        packed = PACK.read_bytes()
        data = json.loads(lzma.decompress(packed))
    rows, guards = check(data)
    chart = c.table(rows)
    summary = dict(source_commit=REVISION, programs=SOURCES, executed=JOBS, guards=guards,
                   evidence=pin.digest(packed), table=pin.digest(chart))
    records = {PACK: packed, s.HERE / "shared_stopped.csv": chart,
               s.HERE / "shared_stopped.json": (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode()}
    for path, content in records.items():
        if w:
            path.write_bytes(content)
        else:
            assert path.read_bytes() == content
    print(REVISION, len(data), "completed groups")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path)
    parser.add_argument("--lab", type=Path)
    args = parser.parse_args()
    run(args.record, args.lab)
