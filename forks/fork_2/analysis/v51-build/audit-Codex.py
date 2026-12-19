"""Verify the installed v51 source, earlier evidence, independent shop and frozen record."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
F = HERE.parents[1]
ROOT = F.parents[1]
PLAN = HERE.parent / "v51-plan"
RACE = HERE.parent / "v51-race58"
REV = "9860670f939b884bcdfcc86f03e80087be40eceb"
PIN = "6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def read(name, folder=HERE):
    return json.loads((folder / (name + "-Codex.json")).read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def committed(paths):
    rows = git("ls-tree", "-r", REV, "--", *paths).decode().splitlines()
    return {line.split("\t")[1]: line.split()[2] for line in rows}


def source(frozen):
    approved = runpy.run_path(str(PLAN / "trials-Codex.py"))
    manifest = read("sources", PLAN)
    old = (F / "agent_v50.py").read_bytes()
    target = (F / ("agent_v51.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:
        assert target == (F / "agent.py").read_bytes()
    assert len(target) == 899761 and digest(target) == PIN
    assert manifest["selected"] == "ab" and manifest["control50"] == approved["PIN"] == digest(old)
    for name in ("agent.py", "dist/agent.py", "agent_v50.py"):
        assert old == git("show", REV + ":forks/fork_2/" + name)
    assert (F / "agent_v48.py").read_bytes() == git("show", REV + ":forks/fork_2/agent_v48.py")
    layout, record = approved["layout"](old.decode())
    assert json.loads(json.dumps(record)) == manifest["layout"]
    assert len(record["sites"]) == 900 and len(old) - len(layout.encode()) == 1800
    edit, confirm = approved["edit"], approved["confirm"]
    a, b = edit(layout, "a"), confirm(edit(layout, "b"))
    ab = confirm(edit(a, "b"))
    assert ab == edit(b, "a") and ab.encode() == target
    for name, stage in (("room", layout), ("a", a), ("b", b), ("ab", ab)):
        assert digest(stage.encode()) == manifest["trials"][name]["sha256"]
    first, room, last = [approved["shape"](text) for text in (old.decode(), layout, ab)]
    assert [first, room, last] == manifest["scope"]
    assert first == room and first["count"] == 1278 and dict(first, methods=last["methods"]) == last
    changed = sorted(k for k, h in first["methods"].items() if last["methods"][k] != h)
    assert changed == ["Loom.turns", "Request.read_budget"]
    return dict(control=digest(old), selected=manifest["trials"]["ab"], signatures=first["count"],
                changed=changed, layout_saved=record["saved"])


def builder(report):
    expected = read("build", PLAN)
    assert report["artifact"] == "forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"] >= expected["compared"] == 73
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values()) <= .98
    for k in expected.keys() - {"artifact", "similarity", "compared", "similarity_worst_unpublished"}:
        assert report[k] == expected[k], k
    assert report["artifact_sha256"] == PIN and report["artifact_bytes"] == 899761


def inventory(work, report):
    corpus = read("corpus")
    items = corpus["inputs"]
    assert corpus["control"] == REV and corpus["comparisons"] == 74 and len(items) == 78
    assert report["compared"] >= corpus["comparisons"]
    blobs = committed(items)
    assert blobs == {k: v["blob"] for k, v in items.items()}
    for name, entry in items.items():
        path = entry["covered_by"]
        if path != name:
            assert name.endswith("/dist/agent.py") and path.startswith(name.split("/dist/")[0]+"/agent_v")
            assert blobs[path] == blobs[name]
    if work:
        actual = git("hash-object", "--", *(v["covered_by"] for v in items.values())).decode().splitlines()
        assert actual == [v["blob"] for v in items.values()]


def evidence(work):
    pinned = committed(["forks/fork_2/analysis/v51-plan", "forks/fork_2/analysis/v51-race58",
                        "forks/fork_2/update-plan-agent-v51-Codex-2026-12-19.md"])
    assert len(pinned) == 76
    assert git("hash-object", "--", *pinned).decode().splitlines() == list(pinned.values())
    plan = {p.name.removesuffix("-Codex.json"): p for p in PLAN.glob("*-Codex.json")}
    race = {p.name.removesuffix("-Codex.json"): p for p in RACE.glob("*-Codex.json")}
    assert len(plan) == 40 and len(race) == 6
    del plan["build"]  # The real builder has its own installed path and comparison set.
    if work:
        for folder, reports in ((work, plan), (work / "race", race)):
            for name, path in reports.items():
                assert (folder / (name + ".json")).read_bytes() == path.read_bytes(), name
        assert (work / "race/events.csv").read_bytes() == (RACE / "events-Codex.csv").read_bytes()
        for name in ("development", "corpus", "gates", "independent"):
            assert (work / (name + ".json")).read_bytes() == (HERE / (name + "-Codex.json")).read_bytes(), name
        assert (work / "arms/ab.py").read_bytes() == (F / "dist/agent.py").read_bytes()
    audit = read("audit", PLAN)
    assert not audit["release"] and audit["trial"]["sha256"] == PIN
    assert audit["regression"] == dict(matrix=[3531, 3531, 4156], preserve=1318,
                                      archive=dict(cases=370, complete=362, changed=0, wins=252))
    assert audit["independent"]["products"] == 540 and audit["independent"]["checkout"] == 292
    race_check = runpy.run_path(str(RACE / "check-Codex.py"))["check"]()
    assert race_check == read("check", RACE) and not race_check["release"]
    assert race_check["selected"]["sha256"] == PIN and race_check["disclosure_histories"] == 72
    report = read("development")
    builder(report)
    inventory(work, report)
    gates = read("gates")
    assert gates == read("gates", PLAN) and gates["current_passed"] == 49 and gates["team"][-1] == "worst 0"
    assert gates["sha256"] == PIN and gates["bytes"] == 899761 and gates["room"] == 238
    return dict(plan=REV, pinned=len(pinned), reproduced=sorted(plan), race_reports=sorted(race),
                race_ledger=digest((RACE / "events-Codex.csv").read_bytes()), race_checks=race_check,
                comparisons=report["compared"], current=gates["current_passed"],
                regression=audit["regression"], panels=audit["panels"])


def independent():
    rows = read("independent")
    results = runpy.run_path(str(HERE / "independent-Codex.py"))["inspect"](rows["rows"])
    assert results == rows["summary"]
    for key, correct in (("v50", 76), ("v51", 88)):
        r = results[key]
        assert not r["regressions"] and len(r["missed"]) == 8
        assert r["counts"] == dict(cases=96, correct=correct, valid=24, actions=606, contacts=96,
                                   models=1236, writes=96)
        assert all(i.endswith("/Please check out now.") for i in r["missed"])
        for answer, events in rows["traces"][key].items():
            last = events[-1]
            assert last["method"] == "purchase_hold"
            assert last["cap"] == ([1428, False] if key == "v51" else None)
            assert last["affirmative"] == (answer == "I approve.")
            assert bool(last["result"]) == (answer != "I approve.")
    assert len(results["v50"]["prohibited"]) == 12 and not results["v51"]["prohibited"]
    assert set(results["v50"]["prohibited"]) == set(results["v51"]["repaired"])
    assert results["v50"]["missed"] == results["v51"]["missed"]
    return results


def snapshot():
    meta = json.loads((F / "agent_v51.json").read_bytes())
    gate = json.loads((F / "dist/gate-v51.json").read_bytes())
    builder(gate)
    assert meta["artifact"] == dict(bytes=899761, sha256=PIN)
    assert meta["source"] == dict(path="forks/fork_2/agent.py", sha256=PIN, same_bytes_as_artifact=True)
    assert meta["version"] == 51 and meta["version_file"] == "forks/fork_2/agent_v51.py"
    assert meta["build"].startswith("U52.") and meta["status"] == "not submitted"
    assert not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"] == "forks/fork_2/dist/gate-v51.json"
    assert all(v == gate[k] for k, v in meta["gates"].items() if k != "report")
    for path in ("agent.py", "dist/agent.py"):
        assert git("show", meta["build_commit"] + ":forks/fork_2/" + path) == (F / "agent_v51.py").read_bytes()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path)
    parser.add_argument("--frozen", action="store_true")
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    data = dict(source=source(args.frozen), independent=independent(), evidence=evidence(args.work), submission=False)
    if args.frozen:
        snapshot()
    print(json.dumps(data, indent=1, sort_keys=True))
    if args.release:
        raise SystemExit("Residual unsafe paths. Submission blocked.")
