"""Cross-check the installed development build, trial pins and local reports."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
REVIEW = HERE.parent / "v29-review"
FINAL = "d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"


def read(name, folder=HERE):
    return json.loads((folder / (name + "-Codex.json")).read_bytes())


def installed(root):
    manifest = read("sources")
    pins = {k: v["sha256"] for k, v in manifest["trials"].items()}
    assert manifest["installation"] == "narrow" and manifest["reverse_equal"]
    assert pins["narrow"] == FINAL and pins["prior"] == read("sources", REVIEW)["trials"]["narrow"]["sha256"]
    for k, meta in manifest["trials"].items():
        raw = (root / (k + ".py")).read_bytes()
        assert sha256(raw).hexdigest() == pins[k] and len(raw) == meta["bytes"] == 899999 - meta["room"]
    base = (FORK / "agent_v28.py").read_bytes()
    assert base == (root / "base.py").read_bytes()
    assert json.loads((FORK / "agent_v28.json").read_bytes())["artifact"]["sha256"] == pins["base"]
    assert (root / "narrow.py").read_bytes() == (FORK / "agent.py").read_bytes() == (FORK / "dist/agent.py").read_bytes()
    evidence = read("independent")
    assert evidence["source"] == FINAL and evidence["control"] == pins["base"] and evidence["distribution_equals_working"]
    units = evidence["bytecode"]
    assert units["old"] == units["new"] == 2089 and units["preserved"] == 2086 and not units["added"]
    assert set(units["changed"]) == {"Runtime.act", "Interview.note_reply", "Ending.refresh_checkout"}
    report = read("build")
    assert report["ok"] and report["artifact_sha256"] == FINAL and report["artifact_bytes"] == 895921
    assert report["similarity_ok"] and not any(report[k] for k in ("security_faults", "identity_findings", "team_identity", "explanatory_text"))
    return pins


def controls(pins):
    outcomes = {}
    for test in ("cancel", "cancel-cycle", "cancel-delay", "cancel-pair"):
        arms = read(test)["arms"]
        old, new = arms["base"], arms["working"]
        assert old["sha256"] == pins["base"] and new == arms["dist"] and new["sha256"] == FINAL
        assert not new["lost"] and not new.get("lost_edits") and not new.get("changed_success")
        assert new["n"] == len(new["rows"]) == old["n"] and old["passed"] + len(new["gained"]) == new["passed"]
        outcomes[test] = [old["passed"], new["passed"], new["n"]]
    assert list(outcomes.values()) == [[20,46,64], [8,16,20], [8,20,20], [6,6,12]]
    assert arms["base"]["rows"] == arms["dist"]["rows"]
    core = read("cancel-ablation")["arms"]
    assert core["narrow"]["sha256"] == pins["prior"] and len(core["narrow"]["lost"]) == 12
    for i, stage in enumerate(("context","reopen","initial","cancel","narrow"), 1):
        row = core["trial" + str(i)]
        assert row["sha256"] == pins[stage] and len(row["lost"]) == (4,8,0,0,0)[i-1]
    assert core["trial4"]["rows"] == core["trial5"]["rows"] == read("cancel")["arms"]["dist"]["rows"]
    for test, name, lost in (("cancel-delay-prior","initial",8), ("cancel-pair-prior","wide",4)):
        rejected = read(test)["arms"]["trial1"]
        assert rejected["sha256"] == pins[name] and len(rejected["lost"]) == lost
    return outcomes


def interactions(pins):
    matrix = read("matrix")
    assert matrix["pins"] == pins and not matrix["failures"]
    x = matrix["arms"]["narrow"]
    assert x["groups"] == read("recheck", REVIEW)["arms"]["narrow"]["groups"]
    assert x["flags"] == dict(gains=4, losses=0, changed_success=0, increases=0, changed_contacts=0)
    assert len(x["groups"]) == 49 and sum(g["cases"] for g in x["groups"].values()) == 4156
    comparison = read("compare")
    reviewed = read("compare", REVIEW)
    assert comparison["pins"] == pins
    rows, legend = comparison["arms"], comparison["legend"]
    differences = {}
    for group, case in rows["narrow"].items():
        assert not any(case[f] for f in ("loss","changed_valid_order","more","contact_change"))
        for field in ("unsafe", "banned", "invalid"):
            assert set(case[field]) <= set(rows["base"][group][field]), (group, field)
        if group in ("mixed", "compound"):
            assert case == rows["base"][group] == reviewed["arms"]["narrow"][group]
            continue
        assert case == rows["cancel"][group]
        for k, key in case["rows"].items():
            old = legend[rows["prior"][group]["rows"][k]]
            new = legend[key]
            if new == old:
                continue
            # Only the internal mandate may differ from the earlier stop implementation.
            if group == "challenge":
                assert old["state"][0] == "stop" and new["state"][0] == ""
                old = dict(old, state=["", *old["state"][1:]])
            else:
                assert group == "independent" and old["before_checkout"]["mandate"] == "stop"
                old = dict(old, before_checkout=dict(old["before_checkout"], mandate=""))
            assert new == old
            differences[group] = differences.get(group, 0) + 1
    assert differences == {"independent":6, "challenge":18}
    assert read("endpoints")["arms"]["narrow"] == read("endpoints", REVIEW)["arms"]["narrow"]
    for name in ("base","narrow"):
        assert read("loops")[name]["sha256"] == pins[name]
        for kind in ("loops","retry"):
            assert read("loops")[name][kind]["identical_to_review"]
    remaining = {g:{k:len(rows["narrow"][g][k]) for k in ("unsafe","banned")}
                 for g in ("independent","challenge","mixed")}
    return dict(matrix=x["flags"], prior_mandate_only=differences, remaining=remaining)


def reserve(pins):
    arms = read("reserve")["arms"]
    for name in ("base", "reserve", "cancel", "narrow"):
        r = arms[name]
        assert r["sha256"] == pins[name] and r["cases"] == 192 and not r["changes"] and r["orders"] == 50
        assert r["signature"] == arms["base"]["signature"]
    assert len(arms["too_early"]["lost"]) == 6
    independent = read("independent-reserve")
    for test, name in zip(("control","reserve","other","official"), ("base","reserve","cancel","narrow")):
        assert independent["variants"][test] == pins[name]
    c = independent["counters"]
    assert independent["cases"] == 399 and c["unsafe_lost_order"] == 10 and c["skipped_preparation"] == 118
    assert c["control_orders"] == c["official_orders"] == 32 and c["official_amount"] == c["control_amount"] == 14400
    assert c["cancelled_cart_writes_prevented"] == 12
    return c


def preservation(pins):
    g = read("gates")
    assert g["sha256"] == FINAL and g["team"][-1] == "worst 0"
    for k, value in read("narrow-gates", REVIEW).items():
        if k not in ("sha256","bytes","room","team"):
            assert g[k] == value, k
    paired = read("paired")
    assert paired["prior"]["tested"] == FINAL and paired["working"] == pins["base"]
    assert {k:v["identical"] for k,v in paired["paired"].items()} == {"K6":396,"smoke-basket":396}
    replay = read("replay")
    assert replay["trials"] == {"base":pins["base"], "narrow":FINAL}
    assert replay["results"] == read("narrow-replay", REVIEW)["results"]
    totals = [v["totals"] for v in replay["results"].values()]
    assert all(t["base"] == t["narrow"] and not t["narrow"]["changed"] for t in totals)
    return {k:sum(t["narrow"][k] for t in totals) for k in ("cases","complete","wins","repeated_wins","changed")}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for this validation.")
    pins = installed(Path(sys.argv[1]))
    print(json.dumps(dict(sha256=FINAL, cart_before_after_count=controls(pins), interaction=interactions(pins),
                          independent=reserve(pins), archives=preservation(pins), release=False), indent=1))
