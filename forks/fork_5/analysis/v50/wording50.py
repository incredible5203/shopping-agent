"""Verify the second candidate's preference regression and the final narrow change."""
from pathlib import Path
import json
import lzma
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pin50 as b
from correction50 import revise
from transfer50 import drivers, load, expected, digest
from duties50 import replay

PRIOR = "f3145db1578e2b73b54ad640070778b57c5df90c"
SECOND = "d9886d913a705862ba8dc97675af4be63435f727ea8e2cdc1808b788fea97caf"


def run(lab):
    t, _, visits = drivers(lab)
    text = revise(t, "PNAL")
    assert b.digest(text.encode()) == SECOND
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "wording.py"
        path.write_text(text)
        rows = list(replay(t, path, "PNAL"))
        return dict(products=visits.products(load(t, path), path), clauses=rows)


def check(record):
    import csv
    import subprocess
    assert b.digest(subprocess.check_output(["git", "show", PRIOR + ":forks/fork_5/agent.py"])) == SECOND
    assert b.source("agent.py") == b.approved() == b.source("dist/agent.py")
    old, new = record["products"], expected()["visits"]["products"]
    assert len(old) == 144 and old.keys() == new.keys()
    diff = [k for k in old if old[k] != new[k]]
    assert len(diff) == 24 and all(k.startswith("30/") and k.split("/")[2] == "2" for k in diff)
    for k in diff:
        a, b1 = old[k], new[k]
        assert a["contacts"] == b1["contacts"] == 1 and a["disclosed"] == b1["disclosed"]
        assert not a["grade"] and a["final"]["decision"] == "decline"
        assert b1["grade"] and b1["final"]["decision"] == "order"
    with (b.HERE / "duties.csv").open() as f:
        final = [r for r in csv.DictReader(f) if r["arm"] == "revised"]
    assert len(final) == len(record["clauses"]) == 58
    waived = []
    for a, b1 in zip(record["clauses"], final):
        assert a["store"] == b1["store"] and a["key"] == b1["key"] and a["channel"] == b1["channel"]
        if a["actions"] != b1["actions"]:
            assert a["key"] in ("waive", "no_approval") and not a["orders"] and int(b1["orders"])
            waived.append((a["store"], a["key"]))
    assert len(waived) == 4
    print("Preference restorations", len(diff), "waivers", waived, digest(record))


if __name__ == "__main__":
    path = b.HERE / "wording.json.xz"
    if len(sys.argv) > 1:
        data = run(Path(sys.argv[1]).resolve())
        if "--record" in sys.argv:
            path.write_bytes(lzma.compress(json.dumps(data, sort_keys=True).encode()))
        assert data == json.loads(lzma.decompress(path.read_bytes()))
    check(json.loads(lzma.decompress(path.read_bytes())))
