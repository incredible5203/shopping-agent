"""Replay the installed bytes at the offer, receipt and payment boundaries."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "v30-plan"
FORK = HERE.parents[1]
DIST = FORK / "dist/agent.py"
OLD = FORK / "agent_v29.py"


def read(stem):
    return json.loads((PLAN / (stem + "-Codex.json")).read_bytes())


def load(stem):
    return runpy.run_path(str(PLAN / (stem + "-Codex.py")))


PINS = read("sources")["trials"]
CHOICE = load("choice-history")
RECORDS = {(r["cell"], r["task"]): r for r in read("choice-history")["episodes"]}
A, R = CHOICE["A"], CHOICE["R"]


def profile(job):
    archive, cell, offset, parts = job
    R["PLAN"]["HISTORY"] = A["read"](CHOICE["OLD"] / "results-Codex.json")["cells"]
    for path, label in ((DIST, "ac"), (OLD, "base")):
        assert A["sha"](path) == PINS[label]["sha256"]
    rows = []
    for i, (path, ep, disk, calls) in enumerate(R["records"]("v29", archive, cell)):
        if i % parts != offset:
            continue
        key = cell, ep["task"]
        assert path.resolve() == OLD
        calls.sort(key=lambda c: c["call"])
        expected, record = CHOICE["EXPECTED"][key], RECORDS[key]
        control, offers, initial, states = CHOICE["measure"](path, ep, disk, calls, expected, None)
        assert control == expected["v29"] and offers == record["histories"]
        result, actual, counts, _ = CHOICE["measure"](DIST, ep, disk, calls, expected, states)
        assert result == control and actual == offers and result["exact"], key
        for arm, observed in (("base", initial), ("trial", counts)):
            assert observed == record["arms"][arm]["operations"], key
        rows.append(dict(cell=cell, task=ep["task"], credit=expected["credited"],
                         matched=result["matched"], steps=result["prefix"], before=initial, after=counts))
    return rows


def replay(archive):
    jobs = [(archive, cell, i, parts) for cell in A["CELLS"]
            for parts in (2 if cell in ("smoke-single", "AE") else 1,) for i in range(parts)]
    with ProcessPoolExecutor(3) as pool:
        rows = sorted((r for group in pool.map(profile, jobs) for r in group),
                      key=lambda r: (r["cell"], r["task"]))
    assert len(rows) == 74 and {(r["cell"], r["task"]) for r in rows} == RECORDS.keys()
    totals = {k: sum(r[k] for r in rows) for k in ("credit", "matched", "steps")}
    assert totals == dict(credit=51, matched=1392, steps=2569)
    for k in ("before", "after"):
        totals[k] = sum((Counter(r[k]) for r in rows), Counter())
    assert (totals["before"]["step_spellings"], totals["after"]["step_spellings"]) == (1195, 74)
    return dict(cases=len(rows), totals=totals, active=[r for r in rows if r["before"].get("offer")])


def verify_rows(rows, report, group):
    reference = report["arms"][group]
    keys = reference["rows"]
    assert json.loads(json.dumps(rows)) == {k: report["legend"][i] for k, i in keys.items()}
    return dict(cases=len(rows), passed=reference["passed"], failed=reference["missed"])


def restrictions():
    text = DIST.read_text()
    control = read("authority-check")
    g = load("authority-check")
    out = {}
    for k, fn in (("fresh", g["replay"]), ("whole", g["loops"]), ("prior", g["C"]["replay"])):
        rows = fn(text)
        ref = control["arms"]["ac"][k]
        assert ref == control["arms"]["trial"][k]
        assert json.loads(json.dumps(rows)) == {i: control["legend"][t] for i, t in ref["rows"].items()}
        out[k] = dict(cases=len(rows), passed=ref["passed"], gained=len(ref["gains"]), lost=len(ref["losses"]))
    boundary = load("authority-boundary")
    direct = boundary["main"]([DIST])
    expected = read("authority-boundary")["arms"]["ac"]
    assert json.loads(json.dumps(direct["arms"][DIST.stem])) == expected
    out["spare"] = dict(cases=len(expected["rows"]), passed=expected["passed"],
                        steps=sum(r["steps"] for r in expected["rows"].values()),
                        model_calls=sum(r["attempts"] for r in expected["rows"].values()))
    money = load("authority-amount")
    agent = g["BUILD"](text)
    rows = {f"{k}/{route}": money["branch"](agent, case, route)
            for (k, case), route in product(money["cases"]().items(), ("direct", "finish"))}
    out["terms"] = verify_rows(rows, read("authority-amount"), "a")
    assert out["terms"]["passed"] == 28
    return out


if __name__ == "__main__":
    assert __debug__
    working = (FORK / "agent.py").read_bytes()
    assert working == DIST.read_bytes() and sha256(working).hexdigest() == PINS["ac"]["sha256"]
    out = dict(sha256=PINS["ac"]["sha256"], control=PINS["base"]["sha256"],
               replay=replay(Path(sys.argv[1])), authority=restrictions())
    assert DIST.read_bytes() == working
    print(json.dumps(out, indent=1))
