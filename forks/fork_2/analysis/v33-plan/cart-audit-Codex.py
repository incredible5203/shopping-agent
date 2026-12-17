"""Verify the frozen baseline, arm pins, adverse controls and cart trial evidence."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
read = lambda name: json.loads((HERE / (name + "-Codex.json")).read_bytes())


def audit():
    prior = read("cart-check")
    stores = read("cart-stores")
    regrant = read("cart-regrant")
    results = read("cart-followup")["results"]
    pins = read("revised")["trials"]
    assert sha256((FORK / "agent_v32.py").read_bytes()).hexdigest() == pins["base"]["sha256"]
    assert pins["reop"] == dict(bytes=899995, room=4,
        sha256="1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205")
    labels = ["build", "prior", "fresh", "nonstock", "stores", "regrant"]
    expected = {"base": [132,160,121,25,220,18], "e": [138,160,121,25,242,28],
                "reop": [148,160,125,25,254,34], "p": [142,160,125,25,228,20]}
    expected.update(rep=expected["reop"], op=expected["p"])
    assert results.keys() == expected.keys()
    for arm, result in results.items():
        assert all(pins[arm][k] == v for k,v in result["pin"].items())
        groups = result["groups"]
        assert [groups[k]["cases"] for k in labels] == [182,164,172,50,342,46]
        assert [groups[k]["clean"] for k in labels] == expected[arm]
        assert groups["nonstock"] == results["base"]["groups"]["nonstock"]
        for name, row in groups.items():
            assert not any(row[k] for k in ("losses","new","more","contacts","changed_success"))
            assert row["clean_orders"] == results["base"]["groups"][name]["clean_orders"]
            assert row["clean"] == results["base"]["groups"][name]["clean"] + len(row["fixes"])
    assert results["rep"]["groups"] == results["reop"]["groups"]
    assert results["p"]["groups"] == results["op"]["groups"]
    for arm, old in (("base","base"), ("p","preference"), ("op","op")):
        groups = results[arm]["groups"]
        for name in ("build","prior","fresh"):
            assert groups[name] == prior[old]["groups"][name]
        assert groups["stores"] == stores["arms"][old]["stats"]
        assert groups["regrant"] == regrant["arms"][old]["stats"]
    for arm, old in (("e","carry"), ("reop","carry_op")):
        assert results[arm]["groups"]["regrant"] == regrant["arms"][old]["stats"]
    for panel in (stores, regrant):
        for arm, row in panel["arms"].items():
            data = {k: panel["records"][row["rows"].get(k,i)] for k,i in panel["arms"]["base"]["rows"].items()}
            assert row["stats"]["clean"] == sum(not r["faults"] for r in data.values())
            assert row["stats"]["sha256"] == sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    assert len(stores["arms"]["partial"]["stats"]["losses"]) == 4
    assert len(stores["arms"]["narrow"]["stats"]["losses"]) == 4
    assert len(stores["arms"]["sticky"]["stats"]["losses"]) == 64
    for arm in ("trial", "co", "cop"):
        assert len(regrant["arms"][arm]["stats"]["losses"]) == 6
        assert len(regrant["arms"][arm]["stats"]["new"]) == 8
    for arm in ("broad", "broad_op"):
        assert len(regrant["arms"][arm]["stats"]["losses"]) == 2
    def trace(arm, case):
        return regrant["records"][regrant["arms"][arm]["rows"]["tumbler/" + case]]
    for arm in ("base", "carry_op"):
        row = trace(arm, "change-only")
        assert row["calls"][row["before"]:] == ["p-e81465=0", "p-e10942=1", "end_without_buying"]
        assert not row["paid"] and not row["faults"]
    assert "missing permitted edit" in trace("trial", "change-only")["faults"]
    assert trace("carry_op", "direct-pref")["faults"] == []
    assert trace("carry_op", "delivered-pref")["amount"] == 927
    assert "edit" in trace("carry_op", "generic")["faults"]
    assert trace("carry_op", "after-preference-stop")["edits"] == 0
    assert "missing permitted purchase" in trace("carry_op", "after-preference")["faults"]
    return dict(panels=labels, counts=expected, selected=pins["reop"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(audit(), indent=1))
