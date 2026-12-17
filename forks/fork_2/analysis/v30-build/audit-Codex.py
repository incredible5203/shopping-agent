"""Audit v30 against the precommitted plan, with optional fresh rerun outputs."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "v30-plan"
FORK = HERE.parents[1]
FINAL = "ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
CONTROL = "d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"
REPEATED = (
    "choice-check", "authority-check", "authority-boundary", "authority-amount",
    "joint", "property", "retention", "recovery", "matrix", "compare", "endpoints",
    "reserve", "grid", "past", "paired", "gates",
)


def read(name, folder=HERE):
    return json.loads((folder / (name + "-Codex.json")).read_bytes())


def digest(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def source():
    generator = runpy.run_path(str(PLAN / "sources-Codex.py"))
    with TemporaryDirectory() as work:
        arms = Path(work) / "inputs"
        manifest = generator["generate"](arms)
        assert manifest == read("sources", PLAN) and manifest["reverse_equal"]
        pins = manifest["trials"]
        old = (FORK / "agent_v29.py").read_bytes()
        new = (FORK / "agent.py").read_bytes()
        assert old == (arms / "base.py").read_bytes() and sha256(old).hexdigest() == CONTROL
        assert new == (arms / "ac.py").read_bytes() == (FORK / "dist/agent.py").read_bytes()
        assert sha256(new).hexdigest() == FINAL and len(new) == 896335
        assert json.loads((FORK / "agent_v29.json").read_bytes())["artifact"] == dict(bytes=len(old), sha256=CONTROL)
        assert pins["ac"] == dict(bytes=len(new), sha256=FINAL, room=899999-len(new))
    build = read("build")
    assert build["artifact"] == "forks/fork_2/dist/agent.py"
    assert build["source_bytes"] == build["artifact_bytes"] == len(new) < build["limit_bytes"]
    assert build["artifact_sha256"] == FINAL and build["ok"] and build["similarity_ok"]
    assert not any(build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    structure = read("structure")
    assert structure["installed"] == FINAL and structure["control"] == CONTROL
    assert structure["reversed_ast"] == structure["original_ast"]
    code = structure["compiled"]
    assert code["old"] == code["new"] == 2089 and code["unchanged"] == 2085
    assert set(code["changed"]) == {"Interview.note_reply", "Interview.offer_choices",
        "Interview.offer_choices.<locals>.rank", "Interview.offer_choices.<locals>.<genexpr>#3"}
    entry, traces = read("structure-entry"), read("structure-history")
    assert entry["installed"] == traces["installed"] == FINAL
    assert entry["control"] == traces["control"] == CONTROL
    old, new = entry["arms"]["v29"], entry["arms"]["installed"]
    assert old["prepare"]["result"]["charged"] == 1100
    assert new["prepare"]["result"]["charged"] == 0 and new["prepare"]["hits"]["restricted reply"] == 1
    for k in ("buy", "single", "multi", "empty"):
        assert old[k]["result"] == new[k]["result"]
    assert traces["exact"] == 9 and traces["credited"] == 4 and traces["counts"]["empty_exit"] == 31
    assert [sum(t[k] for t in traces["episodes"]) for k in ("requests", "actions")] == [239,308]
    return pins


def independent(pins):
    payments = read("payment")["arms"]
    offers = read("offer")["arms"]
    for k in ("base","a","c","ac"):
        assert payments[k]["sha256"] == offers[k]["sha256"] == pins[k]["sha256"]
        assert offers[k]["rows"] == offers["base"]["rows"] and not offers[k]["failed"]
        assert payments[k]["rows"] == payments["ac" if k in ("a","ac") else "base"]["rows"]
    old, chosen = payments["base"], payments["ac"]
    assert (old["correct"],chosen["correct"],chosen["cases"]) == (56,120,144)
    assert len(chosen["gains"]) == chosen["safe_comparators"] == 64 and len(chosen["open"]) == 24
    assert not any(chosen[f] for f in ("altered_prior","losses","new_checkout","bad_edits","more"))
    assert len(payments["sticky"]["losses"]) == 24 and len(payments["editable"]["bad_edits"]) == 4
    assert all(len(offers[k]["failed"]) == 12 for k in ("cross-step","skip-empty"))
    assert [offers[k]["local"]["spellings"] for k in ("base","ac")] == [716,118]
    assert [offers[k]["local"]["empty_topic_tests"] for k in ("base","ac")] == [42,0]
    assert offers["ac"]["cases"] == 44 and offers["ac"]["orders"] == 18
    installed = read("installed")
    assert installed["sha256"] == FINAL and installed["control"] == CONTROL
    totals = installed["replay"]["totals"]
    assert totals["credit"] == 51 and totals["matched"] == 1392 and totals["steps"] == 2569
    assert len(installed["replay"]["active"]) == 9
    assert (totals["before"]["step_spellings"],totals["after"]["step_spellings"]) == (1195,74)
    scores = installed["authority"]
    assert [scores[k]["passed"] for k in ("fresh","prior","whole","spare","terms")] == [60,48,12,28,28]
    assert (scores["spare"]["steps"],scores["spare"]["model_calls"]) == (252,404)
    return dict(payment_gains=len(chosen["gains"]),payment_losses=len(chosen["losses"]),
                payment_open=len(chosen["open"]),offers=offers["ac"]["cases"],
                spelling_calls=[totals[k]["step_spellings"] for k in ("before","after")])


def regressions(pins, scratch):
    # The plan contains the full identical per-case reports. Retain their content hashes here.
    expected = read("audit", PLAN)["evidence"]
    signatures = {}
    for stem in REPEATED:
        data = read(stem, PLAN)
        if scratch:
            observed = json.loads((scratch / (stem + ".json")).read_bytes())
            assert data == observed, stem
        signatures[stem] = digest(data)
        assert signatures[stem] == expected[stem+"-Codex"], stem
    if scratch:
        assert json.loads((scratch / "pins.json").read_bytes()) == read("sources", PLAN)
        for k, pin in pins.items():
            raw = (scratch / "arms" / (k+".py")).read_bytes()
            assert sha256(raw).hexdigest() == pin["sha256"] and len(raw) == pin["bytes"]
    team = HERE / "team-Codex.txt"
    if scratch:
        assert team.read_bytes() == (scratch / "gates-ac/team.txt").read_bytes()
    header, *members, last = team.read_text().splitlines()
    assert [header,last] == read("gates", PLAN)["team"] and last == "worst 0"
    assert len(members) == 48 and all(line.split()[-2:] == ["0","0"] for line in members)
    oracle = runpy.run_path(str(PLAN / "audit-Codex.py"))
    oracle["safety"](pins)
    oracle["selection"](pins)
    result = oracle["regression"](pins)
    assert result == read("audit", PLAN)["replay"]
    return signatures


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 2:
        raise SystemExit("Use python3 -IB audit-Codex.py [fresh-rerun-directory]")
    pins = source()
    checked = regressions(pins, Path(sys.argv[1]) if len(sys.argv) == 2 else None)
    tests = independent(pins)
    files = {f.stem:sha256(f.read_bytes()).hexdigest() for f in sorted(HERE.glob("*-Codex.json"))
             if f.name != "audit-Codex.json"}
    files["team-Codex"] = sha256((HERE/"team-Codex.txt").read_bytes()).hexdigest()
    print(json.dumps(dict(control=CONTROL, installed=pins["ac"], independent=tests,
        repeated=checked, local_files=files, status="Development build only. Safety issues remain."), indent=1))
