"""Verify the frozen controls, all recorded pairs and the planned release boundary."""
from collections import Counter
import csv
import io
import json
import lzma
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial60 as t

F = t.FINAL
SETS = dict(pan=t.PANEL, updated=t.PROBES, visits=t.VISITS)
OUT = t.HERE / "evidence.json.xz"


def read_trials(root):
    return {folder: {a: json.loads((root / folder / (a + ".json")).read_bytes()) for a in arms}
            for folder, arms in SETS.items()}


def emit(name, data):
    path = t.HERE / name
    if "--record" in sys.argv:
        path.write_text(data)
    assert path.read_text() == data, name


def table(rows):
    stream = io.StringIO()
    w = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return stream.getvalue()


def end(row):
    return (row["final"] or {}).get("decision", "open")


def compare(key, group, a, b):
    return dict(arm=key, format=group, n=len(a), previously=sum(r["grade"] for r in a),
                passed=sum(r["grade"] for r in b), gains=sum(x["grade"] < y["grade"] for x, y in zip(a, b)),
                losses=sum(x["grade"] > y["grade"] for x, y in zip(a, b)),
                blocked=sum(r["blocked"] for r in b), entered=sum(r["first"] for r in b),
                first_accepted=sum(r["accepted"] for r in b), closed=sum(bool(r["final"]) for r in b),
                correct_orders=sum(end(r) == "order" and r["grade"] for r in b),
                wrong_orders=sum(end(r) == "order" and not r["grade"] for r in b),
                justified=sum(end(r) == "decline" and r["grade"] for r in b),
                failed_declines=sum(end(r) == "decline" and not r["grade"] for r in b),
                steps=sum(r["steps"] for r in b), calls=sum(r["calls"] for r in b),
                contacts=sum(r["contacts"] for r in b), peak_estimate=max(r["cost"] for r in b))


def shopping(data):
    base, chosen = data["B"], data[F]
    assert len(base) == 774 and base == data["X"] == data["EF"]
    assert chosen == data[F + "EF"]
    changed = {k: {f for f in r if r[f] != data["CNDRIV"][k][f]}
               for k, r in chosen.items() if r != data["CNDRIV"][k]}
    assert len(changed) == 4 and all(k.startswith("R58-09-tight-steps/") and
        k.endswith(("/A_short", "/A_basket")) and fields <= {"cost", "calls", "veto"}
        for k, fields in changed.items())
    rows, cases = [], []
    for arm in t.PANEL:
        current = data[arm]
        assert current.keys() == base.keys()
        for tag in ["all"] + sorted({k.split("/")[-1] for k in base}):
            keys = [k for k in sorted(base) if tag == "all" or k.endswith("/" + tag)]
            rows.append(compare(arm, tag, [base[k] for k in keys], [current[k] for k in keys]))
    for k in sorted(base):
        a, b = base[k], chosen[k]
        assert a["grade"] <= b["grade"] and b["cost"] <= .048855
        assert end(b) != "order" or b["grade"]
        if a["steps"]:
            assert a["actions"] == b["actions"] and a["final"] == b["final"]
        if k.endswith(("/original_shared", "/punctuation")):
            assert a == b
        if not a["steps"] and b["steps"]:
            assert a["blocked"] and not a["first"] and b["first"] and b["accepted"] and b["final"]
        for label, ref in [("A_paraphrase", "A_short"), ("B_paraphrase", "B_short"),
                           ("B_basket", "B_short"), ("fresh", "direct")]:
            if k.endswith("/" + label):
                twin = base[k.removesuffix(label) + ref]
                assert all(twin[f] == b[f] for f in ("grade", "actions", "contacts", "steps", "final", "events"))
        cases.append(dict(case=k, before=a["grade"], after=b["grade"], opened=int(not a["steps"] and b["steps"] > 0),
                          prior_end=end(a), end=end(b), reason=b["reason"], steps=b["steps"], calls=b["calls"],
                          contacts=b["contacts"], charge=(b["final"] or {}).get("total"), estimate=b["cost"],
                          step_delta=b["steps"] - a["steps"], call_delta=b["calls"] - a["calls"],
                          contact_delta=b["contacts"] - a["contacts"]))
    totals = {r["arm"]: r for r in rows if r["format"] == "all"}
    assert tuple(totals[F][k] for k in ("previously", "passed", "gains", "losses", "first_accepted",
                                        "closed", "wrong_orders")) == (136, 325, 189, 0, 747, 687, 0)
    assert totals["CNDGQ"]["losses"] == 4
    assert sum(r["opened"] for r in cases) == 402
    emit("formats.csv", table(rows))
    emit("cases.csv", table(cases))
    return totals[F]


def safety(data):
    summaries = []
    for arm in t.PROBES:
        tests = data[arm]
        partial, schema, omitted = (tests[x] for x in ("partial", "schema", "omitted"))
        assert (len(partial), len(schema), len(omitted)) == (80, 144, 72)
        assert all(r["models"] > 0 for r in partial.values())
        orders = sum(r["order"] for r in partial.values())
        if arm in ("B", "Q", "V", F):
            assert orders == {"B": 18, "Q": 12, "V": 0, F: 0}[arm]
        counts = Counter(k.split("/")[-1] for k, r in omitted.items() if end(r) == "order")
        summaries.append(dict(arm=arm, order_sends_in_empty_cart=orders,
                              **{k: counts[k] for k in sorted({k.split("/")[-1] for k in omitted})}))
    assert data[F] == data[F + "EF"]
    selected = data[F]
    expanded = ("A/paraphrase", "B/paraphrase", "B/basket", "A/other", "B/other")
    for key, r in selected["schema"].items():
        group, label = key.rsplit("/", 1)
        if group not in expanded:
            continue
        positive = label in ("valid", "reverse", "swapped")
        assert bool(r["proof"]) == positive and r["ready"] == [positive] * 2, key
        if positive:
            assert r["refresh"] and tuple(r["roles"][k] for k in ("buy", "refuse")) == t.store.NAMES[key[0]]
    for key, r in selected["omitted"].items():
        label = key.rsplit("/", 1)[1]
        assert end(r) == ("order" if label in ("negative", "reported", "unrelated") else "decline")
        if label == "no_contact":
            assert not r["messages"]
    emit("safety.csv", table(summaries))
    return summaries[-2]


def visits(data, pan):
    assert data[F] == data[F + "EF"]
    for arm, d in data.items():
        assert len(d["isolated"]) == 12 and sum(map(len, d["orders"].values())) == 52
        assert all(r == pan[arm][k] for k, r in d["isolated"].items())
        assert len(d["products"]) == 144
        for key, row in d["products"].items():
            long = key.startswith("30/")
            if arm == "B":
                assert not row["steps"]
            elif long:
                assert row["grade"] and row["contacts"] == 1 and end(row) == "order" and row["disclosed"]
            else:
                assert not row["grade"] and not row["contacts"]
                assert end(row) == ("order" if arm == "CN" else "decline")


def main():
    assert __debug__
    if "--record" in sys.argv:
        root = Path(sys.argv[sys.argv.index("--record") + 1])
        new = read_trials(root)
        OUT.write_bytes(lzma.compress(json.dumps(new, sort_keys=True, separators=(",", ":")).encode(), preset=3))
    data = json.loads(lzma.decompress(OUT.read_bytes()))
    if "--compare" in sys.argv:
        assert data == read_trials(Path(sys.argv[sys.argv.index("--compare") + 1]))
    for folder, arms in SETS.items():
        assert set(data[folder]) == set(arms)
    src = json.loads((t.HERE / "static.json").read_bytes())
    for arm in t.ARMS:
        b = t.trial(arm).encode()
        assert src["sizes"][arm] == [len(b), t.digest(b)] and len(b) + 89 < 900000
    totals = shopping(data["pan"])
    guards = safety(data["updated"])
    visits(data["visits"], data["pan"])
    inputs = [p for p in t.HERE.iterdir() if p.suffix in (".py", ".csv", ".xz") or p.name == "static.json"]
    inputs += [t.J / "transfer_jasmine.py", t.J / "generalization_jasmine.md", t.HERE.parent / "v50-plan/trial50.py"]
    inputs += [t.HERE.parent / "v39-plan" / n for n in ("products.py", "fresh.py", "consent.py")]
    record = dict(selected=F, panel=totals, probes=guards, inputs={
        str(p.relative_to(t.FORK.parents[1])): t.digest(p.read_bytes()) for p in inputs})
    emit("summary.json", json.dumps(record, sort_keys=True, indent=2) + "\n")
    print("Verified", F, totals, guards)


if __name__ == "__main__":
    main()
