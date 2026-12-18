"""Reconstruct the proposed sources and verify recorded evidence without any provider or paid archive."""
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import io
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v33-plan"
CANDIDATE = "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"


def read(name, folder=HERE):
    return json.loads((folder / (name + "-Codex.json")).read_bytes())


def load(name):
    return runpy.run_path(str(HERE / (name + "-Codex.py")))


def joint(pins):
    data = read("joint")
    arms = data["arms"]
    assert arms.keys() == pins.keys() and len(arms) == 29
    original = {}
    totals = {}
    for name, result in arms.items():
        assert result["pin"] == pins[name]
        for group, panel in result["panels"].items():
            refs = {**original.get(group, {}), **panel["records"]}
            if name == "base":
                original[group] = refs
            assert refs.keys() == original[group].keys() and len(refs) == panel["cases"]
            rows = {k: data["records"][v] for k, v in refs.items()}
            assert sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest() == panel["sha256"]
            gains = []
            for key, row in rows.items():
                old = data["records"][original[group][key]]
                assert set(row["errors"]) <= set(old["errors"]), (name, group, key)
                if not old["errors"]:
                    assert old["public"] == row["public"], (name, group, key)
                elif not row["errors"]:
                    gains.append(key)
            assert not (panel["new"] or panel["lost"] or panel["protected"])
            assert panel["gains"] == gains and panel["passed"] == sum(not row["errors"] for row in rows.values())
            if name == "dcis":
                totals[group] = [arms["base"]["panels"][group]["passed"], panel["passed"], panel["cases"]]
        assert result["panels"].keys() == original.keys()
    assert sum(v[2] for v in totals.values()) == 246
    return totals


def shops():
    with redirect_stdout(io.StringIO()):
        load("choice-audit")["verify"]()
    stock = read("stock-audit")
    raw = read("stock-final")
    assert stock["selected"] == raw["pins"]["dcis"] and stock["selected"]["sha256"] == CANDIDATE
    for panel in ("archive", "fresh", "cross"):
        row = raw["arms"]["dcis"][panel]
        assert row["passed"] == stock[panel]["dcis"]["clean"]
        assert not any(row[k] for k in ("losses", "new", "changed_success"))
        if panel != "cross":
            assert not row["changed_contacts"] and not row["lost_writes"]
    budget = read("stock-budget")["arms"]["dcis"]
    assert budget["clean"] == 92 and budget["pin"] == stock["selected"] and not budget["ceiling"]
    handoff = read("handoff")
    for mode in ("bound", "ban", "grant"):
        assert len(handoff["arms"][mode]["limits"]["new"]) == 3
    assert handoff["arms"]["both"]["limits"]["passed"] == 36
    assert handoff["arms"]["both"]["extended"]["passed"] == 12
    assert handoff["arms"]["oracle"]["extended"]["passed"] == 16 and handoff["stale"]["passed"] == 42
    seller = read("seller-revision")["arms"]
    assert (seller["base"]["passed"], seller["base"]["charges"]) == (190, 130)
    for name in ("d", "dcis"):
        arm = seller[name]
        assert arm["cases"] == arm["passed"] == 320 and not arm["charges"]
        assert not any(arm[k] for k in ("lost", "added", "changed_wins", "work"))
        extra = arm["holdout"]
        assert extra["passed"] == 32 and extra["cases"] == 34 and not extra["lost"] and not extra["changed_wins"]
        assert extra["charged"] == ["note literal/buy", "note literal/finish"]
    assert seller["dcis"]["pin"] == CANDIDATE
    assert read("capacity-matrix")["arms"]["store"]["flags"]["losses"] == 16
    assert len(seller["relay"]["holdout"]["lost"]) == 6
    intake = read("intake-final")["arms"]
    assert intake["final"]["sha256"] == CANDIDATE
    for panel, expected in (("legacy", (5,8)), ("entry", (23,44)), ("dispatch", (43,66))):
        assert tuple(x["summary"][panel]["totals"][0] for x in intake.values()) == expected
        after = intake["final"]["summary"][panel]
        assert not (after["lost"] or after["protected"])
    roles = read("intake-window-alias")["archive"]
    assert [sum(x[k] for x in roles.values()) for k in ("parsed","same_end","cart_buy","cart_decline")] == [444,24,0,0]
    return {p:stock[p]["dcis"]["failures"] for p in ("archive", "fresh", "cross")}


def controls(pins):
    matrix = read("matrix")
    assert len(matrix["groups"]) == 49 and sum(x["cases"] for x in matrix["groups"].values()) == 4156
    review, endpoints, reserve = (read(n)["arms"] for n in ("compare", "endpoints", "reserve"))
    for name, pin in pins.items():
        before = matrix["arms"][name]
        assert before["sha256"] == pin["sha256"]
        gains = 4 * ("d" in name) + 14 * ("c" in name)
        assert before["passed"] == 3159 + gains
        assert before["flags"] == dict(gains=gains, losses=0, changed_success=0, increases=0, changed_contacts=0)
        assert reserve[name] == dict(reserve["base"], sha256=pin["sha256"])
        assert all(v == review["base"][k] for k,v in review[name].items())
        for group, panel in endpoints[name].items():
            assert not (panel["losses"] or panel["changed_success"] or panel["changed_contacts"])
            assert len(panel["gains"]) == (6 if "c" in name and group == "orders" else 0)
            assert all(change[0] in panel["gains"] for change in panel["increases"])
    assert reserve["too_early"]["lost"] and reserve["cart_first"]["lost"]
    same = read("preserve")["arms"]
    assert same["base"]["groups"] == same["dcis"]["groups"] and same["dcis"]["pin"] == pins["dcis"]
    assert sum(x["cases"] for x in same["base"]["groups"].values()) == 1318
    matched = read("paired")
    assert matched["working"] == pins["base"]["sha256"] and matched["prior"]["tested"] == CANDIDATE
    assert matched["prior"]["results"] == read("paired-final", OLD)["prior"]["results"]
    assert len(matched["seeds"]) == 36 and sum(v["identical"] for v in matched["paired"].values()) == 792
    gates, previous = read("gates"), read("gates-final", OLD)
    assert gates == dict(previous, **pins["dcis"], team=gates["team"])
    assert gates["team"][0].startswith("artifact "+CANDIDATE+" ") and gates["team"][-1] == "worst 0"
    build = read("build")
    assert build["artifact_sha256"] == CANDIDATE and build["artifact_bytes"] == 899816 and build["ok"]
    return dict(matrix=[3159,3177,4156], preserved=1318, matched=792, recovery=gates["recovery"]["cases"])


def replay(pins):
    result = {}
    for name in ("grid", "past"):
        data, previous = read(name), read(name+"-final", OLD)
        trial = set(pins)-{"base"} if name=="grid" else {"dcis"}
        assert data["trials"] == {k:pins[k]["sha256"] for k in trial}
        assert data["control"] == pins["base"]["sha256"]
        assert data["results"].keys() == previous["results"].keys()
        for version,record in data["results"].items():
            old = previous["results"][version]
            assert record["exceptions"] == old["exceptions"] and record["rows_sha256"] == old["rows_sha256"]
            assert all(not x["changes"] and not x["win"] for x in record["exceptions"])
            for group in [record, *record["groups"].values()]:
                totals = group.get("totals", group)
                assert totals.keys() == trial | {"control"} and all(x==totals["control"] for x in totals.values())
            r = record["totals"]["control"]
            assert r == old["totals"]["control"]
            result[version] = [r["complete"], r["cases"], r["wins"]]
    history = read("history")
    assert history["candidate"] == CANDIDATE and history["exact"] == 74
    assert history["totals"] == dict(credit=51, requests=1392, actions=2569, contacts=204)
    hits = history["counts"]
    assert hits["before_dispatch"] == 2569 and hits["term_check"] == 99 and hits["delivered"] == 204
    assert not any(hits[k] for k in ("active_term","joint_stop","choice_restore","payment_condition"))
    return result


def main():
    with TemporaryDirectory() as work:
        root = Path(work)/"arms"
        pins = load("sources")["generate"](root)
        assert pins == read("sources") and pins["trials"]["dcis"]["sha256"] == CANDIDATE
        record = Path(work)/"pins.json"
        record.write_text(json.dumps(pins))
        assert load("structure")["check"](root, record) == read("structure")
    arms = pins["trials"]
    with redirect_stdout(io.StringIO()) as buffer:
        runpy.run_path(str(HERE/"stock-audit-Codex.py"), run_name="__main__")
    assert json.loads(buffer.getvalue()) == read("stock-audit")
    return dict(control=pins["control"], development=arms["dcis"], joint=joint(arms | pins["components"]),
                remaining=shops(), controls=controls(arms), replay=replay(arms), release=False)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(), indent=1))
    if "--release" in sys.argv:
        raise SystemExit("Release blocked by remaining unauthorized payments and cart writes")
