"""Check the exact v50-plan answer deltas against v50 and three fresh single-edit replays."""
import csv
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import suite51arms as arms

STUDY = HERE.parent / "v50-plan"
CHANGES = {"fresh": 8, "study/control": 12, "study/full": 32, "study/visits": 4}
TABLE = HERE / "suite51-changes.csv"


def digest(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def packed(name):
    return json.loads(lzma.decompress((STUDY / (name + ".json.xz")).read_bytes()))


def outcomes():
    # The earlier, independently recorded EF experiment used v49. Only its
    # four affected groups are admissible, after ruling out any v50 change.
    return {"fresh": packed("other-EF")["fresh"], "study/control": packed("answers")["control"],
            "study/full": packed("old-EF"), "study/visits": arms.controls.frozen.old.visits(packed("prior-EF"))}


def describe(group, key, a, b):
    info = dict(group=group, index=key, first_change="Interview.hear_answer", v50=digest(a), v51=digest(b))
    if group == "study/control":
        assert a["reading"] == "blank" and a["delivery"] in ("raw","value","answer","reply")
        assert a["state"] == "ordinary" and a["phase"] == "retry"
        assert a["kind"] == "lost" and not a["active"] and not a["added"]
        assert dict(a, kind="told", active=["fabric: wool"], added=["fabric: wool"]) == b
        return dict(info, product="scarf", text=a["text"], active="fabric: wool", change="stored fact")
    if group == "study/visits":
        assert a["order"] == b["order"] and a["case"] == b["case"]
        return dict(info, change="repeat of " + a["case"], order=a["order"])
    if group == "study/full":
        assert key.startswith("revision/") and key.endswith("/blank/direct")
        assert a["readings"] == b["readings"] == [{}, {}] and a["cue"] == b["cue"]
        a, b = a["result"], b["result"]
    else:
        assert group == "fresh" and a["panel"] == "answer" and a["fault"] == "revised"
    assert a.keys() == b.keys() and {k for k in a if a[k] != b[k]} <= {
        "actions","amount","events","grade","lines","micro","models","seconds","steps"}
    assert len(a["events"]) == len(b["events"]) == 5 and a["events"][:-1] == b["events"][:-1]
    u,v = a["events"][-1],b["events"][-1]
    assert u["step"] == "hear_answer" and u["kind"] == "lost" and u["active"] == []
    assert len(v["active"]) == 1 and v["active"][0].startswith(a["field"] + ": ")
    assert dict(u, active=v["active"], kind="told") == v
    fact = v["active"][0]
    assert fact.split(": ",1)[1] in b["answer2"] and a["answer2"] == b["answer2"]
    assert a["models"][:9] == b["models"][:9]
    assert [setup[0] for setup in a["models"][7:10]] == ["hear","hear","loop"]
    assert a["models"][9] != b["models"][9] and b["models"][9][0] == "loop"
    assert a["end"] == "order" and a["contacts"] == 2 and a["calls"] == 12
    assert b["grade"] == 1 and b["score"] == int(group == "study/full")
    assert a["amount"] == 1200 and b["amount"] == (1200 if a["grade"] else 2200)
    assert (a["lines"] == b["lines"]) == bool(a["grade"])
    assert b["steps"] == a["steps"] + 4 <= b["steps_allowed"]
    assert b["micro"] - a["micro"] in (20, 30) and b["micro"] < 48855
    return dict(info, product=b["product"], text=b["answer2"], active=fact, first_new_request=10,
                change="retained" if a["grade"] else "gained" if b["score"] else "unscored",
                old_grade=a["grade"], grade=b["grade"], scored=b["score"], contacts=b["contacts"], calls=b["calls"],
                old_amount=a["amount"], amount=b["amount"], old_steps=a["steps"], steps=b["steps"],
                extra_micro=b["micro"] - a["micro"], old_actions=a["actions"], actions=b["actions"])


def compare(control, record=False):
    reference = (STUDY / "replay.csv").read_bytes()
    assert sha256(reference).hexdigest() == "563f55242d643e49519a807bb16febd420e4ea7bd456a3d1a92c26952a7a6197"
    earlier = {r["group"]:r for r in csv.DictReader(io.StringIO(reference.decode()))}
    assert CHANGES == {k:int(r["changed"]) for k,r in earlier.items() if int(r["changed"])}
    results = dict(control)
    rows = []
    for group, values in outcomes().items():
        old = control[group]
        assert digest(old) == earlier[group]["control"] and digest(values) == earlier[group]["candidate"]
        assert len(old) == len(values) == int(earlier[group]["records"])
        results[group] = values
        if isinstance(old, dict):
            assert old.keys() == values.keys()
        indices = sorted(old) if isinstance(old, dict) else range(len(old))
        changes = [i for i in indices if old[i] != values[i]]
        assert len(changes) == CHANGES[group]
        for i in changes:
            rows.append(describe(group, i, old[i], values[i]))
    for panels, hits in ((control, 56), (results, 72)):
        revisions = {k: v["result"] for k, v in panels["study/full"].items() if k.startswith("revision/")}
        assert len(revisions) == 96 and sum(r["grade"] for r in revisions.values()) == hits
        if panels is results:
            conditional = {k: r for k, r in revisions.items() if "if it fits" in r["answer2"]}
            assert len(conditional) == 32
            assert all(k in conditional and r["end"] == "order" for k,r in revisions.items() if not r["grade"])
            assert sum(not r["grade"] for k,r in conditional.items() if "/conflict/" in k) == 16
            assert sum(not r["grade"] for k,r in conditional.items() if "/blank/" in k) == 8
        for visit in panels["study/visits"]:
            assert digest(panels["study/full"][visit["case"]]) == visit["sha256"]
    assert {r["order"] for r in rows if "order" in r} == {"forward","mixed","repeat","reverse"}
    assert [sum(r["change"] == label for r in rows) for label in ("gained","retained","unscored")] == [16,16,8]
    assert sum(r.get("extra_micro",0) for r in rows) == 1050
    assert len(control) == len(results) == 91 and sum(map(len, results.values())) == 35730 and len(rows) == 56
    arms.verify(control, results)
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if record:
        TABLE.write_text(out.getvalue())
    assert out.getvalue() == TABLE.read_text()
    return results, rows


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == arms.controls.ROOT
    from panels51 import baseline
    data, rows = compare(baseline(), "--record" in sys.argv)
    print("Verified", len(data), "groups and", len(rows), "reviewed changes", CHANGES)
