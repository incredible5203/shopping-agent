"""Verify the installed v52 source, earlier evidence, independent shop and frozen record."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
F = ROOT / "forks/fork_2"
PLAN = F / "analysis/v52-plan"
RACE = F / "analysis/v51-race58"
REV = "64f6df6d19128530b8f655862a65cc8c10a61723"
PIN = "6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163"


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
    old = (F / "agent_v51.py").read_bytes()
    target = (F / ("agent_v52.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:
        assert target == (F / "agent.py").read_bytes()
    assert len(target) == 898931 and digest(target) == PIN
    assert manifest["selected"] == "ab" and manifest["trials"]["u51"]["sha256"] == approved["PIN"] == digest(old)
    for name in ("agent.py", "dist/agent.py", "agent_v51.py"):
        assert old == git("show", REV + ":forks/fork_2/" + name)
    layout, record = approved["layout"](old.decode())
    assert record == manifest["layout"] and record["count"] == 1400 and record["saved"] == 2800
    edit = lambda src, key: approved["final"](src, key, False, False)
    first, second = edit(layout, "a"), edit(layout, "b")
    both = edit(first, "b")
    assert both == edit(second, "a") and both.encode() == target
    for name, stage in (("u51", old.decode()), ("room", layout), ("a", first), ("b", second), ("ab", both)):
        assert digest(stage.encode()) == manifest["trials"][name]["sha256"]
        assert approved["shape"](stage) == manifest["scope"][name]
    start, end = [manifest["scope"][k] for k in ("u51","ab")]
    assert start == manifest["scope"]["room"] and start["count"] == 1278 and dict(start, methods=end["methods"]) == end
    changed = sorted(k for k, h in start["methods"].items() if end["methods"][k] != h)
    assert changed == ["CartGate.tell_total", "Interview.note_reply", "Loom.turns"]
    return dict(control=digest(old), selected=manifest["trials"]["ab"], signatures=start["count"],
                changed=changed, layout_saved=record["saved"])


def builder(report):
    expected = read("build", PLAN)
    assert report["artifact"] == "forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"] >= expected["compared"] == 76
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values()) <= .98
    for k in expected.keys() - {"artifact", "similarity", "compared", "similarity_worst_unpublished"}:
        assert report[k] == expected[k], k
    assert report["artifact_sha256"] == PIN and report["artifact_bytes"] == 898931


def inventory(work, report):
    corpus = read("corpus")
    items = corpus["inputs"]
    assert corpus["control"] == REV and corpus["comparisons"] == 76 and len(items) == 80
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
    pinned = committed(["forks/fork_2/analysis/v52-plan", "forks/fork_2/update-plan-agent-v52-Codex-2026-12-19.md"])
    assert len(pinned) == 43
    assert git("hash-object", "--", *pinned).decode().splitlines() == list(pinned.values())
    plan = {p.name.removesuffix("-Codex.json"): p for p in PLAN.glob("*-Codex.json")}
    del plan["build"]
    assert len(plan) == 20
    if work:
        for name, path in plan.items():
            assert (work / (name + ".json")).read_bytes() == path.read_bytes(), name
        assert (work / "events.csv").read_bytes() == (RACE / "events-Codex.csv").read_bytes()
        assert (work / "chronology.json").read_bytes() == (RACE / "field-Codex.json").read_bytes()
        for name in ("development", "corpus", "gates", "independent"):
            assert (work / (name + ".json")).read_bytes() == (HERE / (name + "-Codex.json")).read_bytes(), name
        assert (work / "arms/ab.py").read_bytes() == (F / "dist/agent.py").read_bytes()
    audit = read("audit", PLAN)
    assert not audit["release"] and audit["identity"]["trial"]["sha256"] == PIN
    assert audit["shops"]["ab"]["correct"] == 300 and audit["shops"]["ab"]["valid"] == 120
    assert audit["controls"]["basket"]["pay"] == 156 and audit["controls"]["basket"]["edit"] == 24
    reg = read("regression", PLAN)
    assert reg["matrix"]["per_trial"]["ab"] == 3531 and reg["matrix"]["cases"] == 4156
    assert reg["preserved"] == 1318 and reg["total"] == dict(cases=370, complete=362, changed=0, wins=252)
    report = read("development")
    builder(report)
    inventory(work, report)
    gates = read("gates")
    assert gates == read("gates", PLAN) and gates["current_passed"] == 49 and gates["team"][-1] == "worst 0"
    assert gates["sha256"] == PIN and gates["bytes"] == 898931 and gates["room"] == 1068
    return dict(plan=REV, pinned=len(pinned), reproduced=sorted(plan), comparisons=report["compared"],
                current=gates["current_passed"], histories=reg["total"], matrix=reg["matrix"], controls=reg["preserved"],
                retained_risks=audit["controls"]["basket"], shops=audit["shops"]["ab"])


def independent():
    rows = read("independent")
    results = runpy.run_path(str(HERE / "independent-Codex.py"))["summarize"](rows["rows"])
    assert results == rows["summary"]
    prior, current = [results["totals"][k] for k in ("v51","v52")]
    for k in ("cases","valid","calls","models","missed"):
        assert prior[k] == current[k], k
    assert prior == dict(cases=144, correct=72, valid=48, calls=1272, models=1824, prohibited=60, missed=12)
    assert current == dict(prior, correct=120, prohibited=12)
    assert len(results["changes"]) == 48
    for key, row in rows["rows"]["v52"].items():
        reason = key.split("/")[-1]
        assert row["status"] == {"other": "prohibited", "stop": "missed"}.get(reason,"correct")
    return dict(totals=results["totals"], repaired=len(results["changes"]))


def snapshot():
    meta = json.loads((F / "agent_v52.json").read_bytes())
    gate = json.loads((F / "dist/gate-v52.json").read_bytes())
    builder(gate)
    assert meta["artifact"] == dict(bytes=898931, sha256=PIN)
    assert meta["source"] == dict(path="forks/fork_2/agent.py", sha256=PIN, same_bytes_as_artifact=True)
    assert meta["version"] == 52 and meta["version_file"] == "forks/fork_2/agent_v52.py"
    assert meta["build"].startswith("U53.") and meta["status"] == "not submitted"
    assert not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"] == "forks/fork_2/dist/gate-v52.json"
    assert all(v == gate[k] for k, v in meta["gates"].items() if k != "report")
    for path in ("agent.py", "dist/agent.py"):
        assert git("show", meta["build_commit"] + ":forks/fork_2/" + path) == (F / "agent_v52.py").read_bytes()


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
