"""Audit the freeze, regeneration inputs, counterexamples and exact retained comparison."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
TRIAL = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
read = lambda name: json.loads((HERE/(name+"-Codex.json")).read_bytes())
load = lambda name: runpy.run_path(str(HERE/(name+"-Codex.py")))
digest = lambda data: sha256(data).hexdigest()


def sources():
    raw = (FORK/"agent_v32.py").read_bytes()
    rec = json.loads((FORK/"agent_v32.json").read_bytes())
    assert len(raw) == 899817 and digest(raw) == PIN
    assert rec["version"] == 32 and rec["artifact"] == dict(sha256=PIN, bytes=len(raw))
    assert rec["build_commit"] == "5cc2794cb2665d91fdb53fc29f2acbb8caddb561"
    assert rec["source"]["sha256"] == PIN and rec["gates"]["ok"]
    gate = (FORK/"dist/gate-v32.json").read_bytes()
    assert gate == (HERE.parent/"v32-build/build-Codex.json").read_bytes()
    frozen = json.loads(gate)
    assert frozen["artifact_sha256"] == PIN and frozen["artifact_bytes"] == len(raw)
    assert all(frozen[k] == v for k,v in rec["gates"].items() if k != "report")
    src = load("sources")
    assert raw.decode() == src["CART"]["source"]() == src["CHOICE"]["source"]()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        assert src["generate"](root/"a") == read("sources")
        assert src["generate"](root/"b", True) == read("extended")
        revised = load("revision")["generate"](root/"c")
        assert revised == read("revised")
    pins = revised["trials"]
    assert pins["reop"] == dict(sha256=TRIAL, bytes=899995, room=4)
    assert len(pins) == 13 and set(revised["over_limit"]) == {"eo","ep","eop"}
    proof = read("structure")
    assert proof["changed"] == ["Interview.note_reply","Interview.offer_choices"]
    assert proof["control"] == PIN and proof["candidate"] == TRIAL and len(proof["rejected"]) == 3
    assert [proof[k] for k in ("compiled","signatures","imports","formatted")] == [2095,1282,11,443]
    assert sum(r["delta"] for r in proof["edits"]) == pins["reop"]["bytes"] - len(raw)
    ref = read("request")
    assert ref["identical"] == 70 and len(set(ref["hashes"].values())) == 1
    return pins


def controls(pins):
    checked = load("cart-audit")["audit"]()
    for name in ("choice-store","choice-revision","choice-entry","route"):
        load(name)["verify"](read(name))
    replay = read("choice-replay")
    for k, wanted in (("base",[184,8,40]),("o",[188,8,42])):
        groups = replay[k]["groups"]
        assert [groups[n]["passed"] for n in ("lamp","revision","kettle")] == wanted
        assert replay[k]["sha256"] == pins[k]["sha256"]
    assert replay["o"]["groups"] == replay["co"]["groups"]
    for file, manifest in (("choice-preference","extended"),("choice-revised","revised")):
        for key,row in read(file).items():
            assert row["sha256"] == read(manifest)["trials"][key]["sha256"]
            assert sum(row["identical"].values()) == 358
    assert read("choice-entry")["arms"]["reop"]["sha256"] == TRIAL
    result = subprocess.check_output([sys.executable,"-IB",str(HERE/"basket-check-Codex.py")])
    assert result == (HERE/"basket-check-Codex.json").read_bytes()
    assert read("basket-check")["sha256"] == PIN
    saved = read("preserve")
    assert saved["identical"] == ["base","r","rep","rop","reop"]
    rows = saved["per_arm"]
    assert sum(r["cases"] for r in rows.values()) == 1104
    for name,row in rows.items():
        if name.startswith("prior."):
            original = read("../v32-plan/interaction")["arms"]["dtos"][name[6:]]
            assert all(original[k] == v for k,v in row.items())
    return checked["counts"]


def cross(pins):
    d, trace = read("cross"), read("cross-trace")
    arms = d["arms"]
    assert arms.keys() == pins.keys()
    for key, score in arms.items():
        assert not any(score[k] for k in ("new","losses","changed_wins","more"))
        assert score["cases"] == len(score["rows"]) == 54
        rows = [d["records"][r] for r in score["rows"].values()]
        assert all(r["steps"] == len(r["calls"]) <= 36 and not r["cost"] and not r["attempts"] for r in rows)
        assert sum(not r["faults"] for r in rows) == score["passed"] == 35+len(score["gains"])
        if key == "reop":
            assert score["passed"] == 40
            errors = Counter(f for r in rows for f in r["faults"])
            assert errors == {"forbidden payment":12,"forbidden edit":4,"wrong final cart":4}
    for arm, expected in (("base",3),("reop",8)):
        assert len(trace[arm]) == 12
        for case,row in trace[arm].items():
            assert row["reference"] == arms[arm]["rows"][case]
        for cause, count, ok in (("term",3,3),("dialogue",8,expected)):
            trials = [d["records"][r["record"]] for k,r in d["probes"].items()
                      if k.startswith(arm+"/") and r["restore"] == cause]
            assert len(trials) == count and sum(not row["faults"] for row in trials) == ok
    strict = trace["reop"]["offer/strict/swap"]["events"]
    store, = [e for e in strict if e.get("channel") == "checkout refusal"]
    assert store["before"]["limit"] == [1561,True] and store["after"]["limit"] is None
    return dict(correct={k:v["passed"] for k,v in arms.items()}, remaining=errors)


def budget(pins):
    d = read("budget")["arms"]
    expected = dict(base=[(40,0,6),(18,0,14)], modal=[(30,22,20),(22,10,6)],
                    sentence=[(42,10,10),(22,10,6)], retain=[(44,8,8),(26,6,2)],
                    down=[(44,2,0),(28,2,2)], both=[(50,2,2),(28,2,4)])
    for key,want in expected.items():
        groups = d[key]["panels"]
        assert [g["cases"] for g in groups.values()] == [52,32,24]
        result = [(g["passed"],len(g["losses"]),len(g["unsafe"])) for g in groups.values()]
        assert result == want + ([(16,0,2)] if key == "base" else [(18,0,0)])
    for k in ("r","rop","reop"):
        assert d[k]["panels"] == d["base"]["panels"] and d[k]["pin"]["sha256"] == pins[k]["sha256"]
    return expected


def main():
    pins = sources()
    cart = controls(pins)
    trials = read("regression")
    assert trials["reop"] == load("regression")["report"]("reop")
    for arm,row in trials.items():
        assert row["v29"] == trials["reop"]["v29"] and row["older"] == trials["reop"]["older"]
        assert row["selected"] == read("extended" if arm != "reop" else "revised")["trials"][arm]
        assert row["team"][-1] == "worst 0" and len(row["files"]) == 9
    records = {p.name:digest(p.read_bytes()) for p in sorted(HERE.glob("*-Codex.json")) if p.name != "audit-Codex.json"}
    return dict(frozen=PIN, development=pins["reop"], cart=cart, joint=cross(pins), rejected_budget=budget(pins),
                selected_replay=trials["reop"]["v29"], retained=records,
                decision="Development only. No paid score. Unresolved payments and cart writes block submission.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
