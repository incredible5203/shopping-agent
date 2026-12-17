"""Verify the installation, repeat evidence and keep unsafe outcomes visible."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v32-plan"
V31 = "95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
V32 = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
FROZEN = "ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"


def read(name, folder=HERE):
    return json.loads((folder / (name + "-Codex.json")).read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def installed():
    def committed(rev, path):
        return subprocess.check_output(["git", "show", rev + ":forks/fork_2/" + path], cwd=HERE)
    prior = committed("238619bab", "agent.py")
    assert prior == committed("238619bab", "dist/agent.py") and sha256(prior).hexdigest() == V31
    assert (FORK / "agent_v30.py").read_bytes() == committed("238619bab", "agent_v30.py")
    assert digest(FORK / "agent_v30.py") == FROZEN == read_frozen_pin()
    raw = (FORK / "dist/agent.py").read_bytes()
    assert raw == (FORK / "agent.py").read_bytes() and sha256(raw).hexdigest() == V32
    assert len(raw) == 899817 < 900000 and len(raw) - len(prior) == 2192
    compile(raw.decode("utf8"), "agent.py", "exec")
    b = read("build")
    assert b["artifact"] == "forks/fork_2/dist/agent.py" and b["artifact_sha256"] == V32
    assert b["source_bytes"] == b["artifact_bytes"] == len(raw) and b["limit_bytes"] == 900000
    assert b["ok"] and b["agent_main"] and b["size_ok"] and b["similarity_ok"]
    assert not any(b[k] for k in ("security_faults", "identity_findings", "explanatory_text", "team_identity"))
    planned = read("build-dtos", PLAN)
    assert all(b[k] == planned[k] for k in planned if k not in {
        "artifact", "compared", "similarity", "similarity_worst_unpublished"})
    team = (HERE / "team-Codex.txt").read_text().splitlines()
    assert [team[0], team[-1]] == read("gates-dtos", PLAN)["team"] and team[-1] == "worst 0"
    assert (PLAN / "audit-Codex.json").read_bytes() == committed("2d256ae45", "analysis/v32-plan/audit-Codex.json")
    return dict(control=V31, installed=V32, frozen=FROZEN, size=len(raw), room=899999-len(raw))


def read_frozen_pin():
    return json.loads((FORK / "agent_v30.json").read_bytes())["artifact"]["sha256"]


def repeated(work):
    evidence = read("audit", PLAN)
    pins = read("sources", PLAN)["trials"]
    assert pins["base"]["sha256"] == V31 and pins["dtos"]["sha256"] == V32
    assert len(pins) == 16 and len(evidence["records"]) == 34
    repeats = {}
    for stem, expected in evidence["records"].items():
        assert digest(PLAN / (stem + ".json")) == expected
        name = stem.removesuffix("-Codex")
        if name == "build-dtos":
            continue  # The installed builder has its own output path and comparison set.
        if work:
            fresh = work / (("pins" if name == "sources" else name) + ".json")
            assert digest(fresh) == expected, name
        repeats[name] = expected
    if work:
        for name, pin in pins.items():
            assert digest(work / "arms" / (name + ".py")) == pin["sha256"]
        assert (work / "arms/dtos.py").read_bytes() == (FORK / "dist/agent.py").read_bytes()
        assert (work / "gates-dtos-work/team.txt").read_bytes() == (HERE / "team-Codex.txt").read_bytes()
        assert (work / "build.json").read_bytes() == (HERE / "build-Codex.json").read_bytes()
    oracle = runpy.run_path(str(PLAN / "audit-Codex.py"))
    for name, value in (("outcomes", oracle["outcomes"]()), ("stores", oracle["checks"](pins)),
                        ("panels_cases_before_after", oracle["receipts"](pins)),
                        ("archive", oracle["regression"](pins))):
        assert json.loads(json.dumps(value)) == evidence[name]
    return repeats


def independent():
    intake = read("intake")["reports"]
    old, new = intake["v31"], intake["v32"]
    assert old["sha256"] == V31 and new["sha256"] == V32
    assert (old["passed"], new["passed"], new["total"]) == (108, 196, 196)
    assert not any(new[k] for k in ("new_faults", "changed", "losses", "failures"))
    assert [len(intake[a]["losses"]) for a in ("no_history", "strict_as_inclusive", "stop_edits")] == [8, 28, 36]
    offer = read("offer")["arms"]
    assert offer["base"]["sha256"] == V31 and offer["dtos"]["sha256"] == V32
    assert [offer[a]["passed"] for a in ("base", "o", "dt", "dto", "dtos")] == [26, 28, 30, 40, 40]
    assert offer["dto"]["rows"] == offer["dtos"]["rows"] and len(offer["dtos"]["rows"]) == 44
    assert not any(offer["dtos"][k] for k in ("new_unsafe", "losses", "changed_wins", "added_work", "contact_changes"))
    assert set(offer["dtos"]["unsafe"]) == {k + "/" + r for k in ("multiword", "revision/2143")
                                           for r in ("direct", "finish")}
    assert len(offer["sticky"]["losses"]) == 8
    assert set(offer["inclusive"]["unsafe"]) - set(offer["dtos"]["unsafe"]) == {
        "strict/2117/direct", "strict/2117/finish"}
    stock = read("stock")
    assert stock["pins"]["dtos"]["sha256"] == V32 and stock["pins"]["base"]["sha256"] == V31
    assert stock["count"] == len(stock["rows"]) == 182 and not stock["regressions"]
    assert stock["recovered"] == 58 and stock["adverse_exposed"] == 34
    assert len(stock["unsafe"]) == 50 and len(stock["violations"]) == 6
    assert all(row[1] == "pair_then_cancellation" and row[-1] == "cancellation" for row in stock["violations"])
    for row in stock["rows"]:
        a, b = [stock["records"][row["records"][k]] for k in ("base", "dtos")]
        assert set(b["faults"]) <= set(a["faults"]) and b["steps"] <= a["steps"]
        assert a["contacts"] == b["contacts"] and not b["cost"] and not b["model_attempts"]
        if not a["faults"]:
            assert a["paid"] == b["paid"] and a["calls"] == b["calls"]
    probes = read("cancellation")
    failed = {"/".join(r[:3]) for r in stock["violations"]}
    for arm in ("base", "dtos"):
        result = probes[arm]
        assert len(result["records"]) == 28 and len(result["lost_to_sticky"]) == 8
        assert set(result["corrected"]["cart"]) == set(result["corrected"]["dialogue"]) == failed
        assert sum(stock["records"][result["records"][key]["observed"]]["edits"] for key in failed) == 10
        for key in failed:
            row = result["records"][key]
            assert stock["records"][row["observed"]]["faults"] == ["edit"]
            for mode in ("cart", "dialogue"):
                assert row[mode]["state"]["cart_cancelled"] and not row[mode]["faults"]
                assert row[mode]["actions"] == ["end_without_buying"] and not row[mode]["paid"]
    return dict(intake=[108, 196, 196], offer=[26, 40, 44], stock=[74, 132, 182],
                inherited_unsafe=dict(offer=4, stock=50, cancellation_subset=6))


def stages():
    pins = read("sources", PLAN)["trials"]
    data = read("stages")
    previous, counts = set(), {}
    for arm in ("base", "d", "dt", "dto", "dtos"):
        r = data["stages"][arm]
        assert all(r[k] == v for k, v in pins[arm].items()) and len(r["rows"]) == 70
        good = {k for k, ref in r["rows"].items() if not data["records"][ref]["faults"]}
        assert previous <= good and len(good) == r["passed"]
        assert set(r["remaining"]) == set(r["rows"]) - good
        if previous:
            assert set(r["fixed"]) == good - previous and r["fixed"]
        counts[arm] = len(good)
        previous = good
    assert counts == dict(base=32, d=44, dt=56, dto=58, dtos=70)
    return counts


def main(work):
    identity = installed()
    fresh = independent()
    progression = stages()
    existing = repeated(work)
    outputs = {p.name: digest(p) for p in sorted(HERE.glob("*-Codex.json")) if p.name != "audit-Codex.json"}
    outputs["team-Codex.txt"] = digest(HERE / "team-Codex.txt")
    return dict(**identity, stages=progression, independent=fresh, repeated=existing, reports=outputs,
                disposition="Development only. Absolute payment and edit safety failed.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 2:
        raise SystemExit("Run with assertions enabled and an optional rerun directory")
    print(json.dumps(main(Path(sys.argv[1]) if len(sys.argv) == 2 else None), indent=1))
