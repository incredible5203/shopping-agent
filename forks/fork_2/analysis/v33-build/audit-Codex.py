"""Verify the installed v33 work, archived comparison digests and independent receipts."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v33-plan"
BASE = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
FINAL = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
REV = "4a23cae8d45c53f34cfd1bde090a442cf912c75c"
read = lambda name, where=HERE: json.loads((where/(name+"-Codex.json")).read_bytes())
load = lambda name, where=HERE: runpy.run_path(str(where/(name+"-Codex.py")))
digest = lambda path: sha256(path.read_bytes()).hexdigest()


def committed(revision, name):
    return subprocess.check_output(["git","show",revision+":forks/fork_2/"+name],cwd=FORK)


def production(work):
    base = (FORK/"agent_v32.py").read_bytes()
    assert base == committed(REV, "agent.py") == committed(REV, "dist/agent.py")
    assert base == committed("abcb2324c","agent_v32.py") and sha256(base).hexdigest() == BASE
    for name in ("agent_v32.json","dist/gate-v32.json"):
        assert (FORK/name).read_bytes() == committed("abcb2324c",name)
    assert (PLAN/"audit-Codex.json").read_bytes() == committed(REV,"analysis/v33-plan/audit-Codex.json")
    raw = (FORK/"dist/agent.py").read_bytes()
    assert raw == (FORK/"agent.py").read_bytes() and sha256(raw).hexdigest() == FINAL
    assert len(raw) == 899995 < 900000 and len(raw)-len(base) == 178
    compile(raw.decode("utf-8","strict"), "agent.py", "exec")
    ops = load("revision", PLAN)["OPS"]
    pins = read("revised", PLAN)["trials"]
    prior = base
    order = {"base":len(base)}
    label = ""
    for k in "reop":
        label += k
        prior = ops[k](prior.decode()).encode()
        assert sha256(prior).hexdigest() == pins[label]["sha256"]
        order[label] = len(prior)
    assert raw == prior
    if work:
        for folder, source in (("arms","sources"),("extended","extended"),("revised","revised")):
            for k, pin in read(source, PLAN)["trials"].items():
                assert digest(work/folder/(k+".py")) == pin["sha256"]
        assert (work/"revised/reop.py").read_bytes() == raw
    return order


def builder(work):
    b = read("build")
    old = read("build-final", PLAN)
    assert b["source_bytes"] == b["artifact_bytes"] == 899995 and b["artifact_sha256"] == FINAL
    assert b["artifact"] == "forks/fork_2/dist/agent.py"
    assert b["ok"] and b["agent_main"] and b["size_ok"] and b["similarity_ok"]
    assert not any(b[k] for k in ("security_faults","explanatory_text","identity_findings","team_identity"))
    delta = [k for k in old if old[k] != b[k]]
    assert set(delta) <= {"artifact","compared","similarity","similarity_worst_unpublished"}
    team = HERE/"team-Codex.txt"
    rows = team.read_text().splitlines()
    assert [rows[0],rows[-1]] == read("gates-final",PLAN)["team"] and rows[-1] == "worst 0"
    if work:
        assert team.read_bytes() == (work/"gates-final-work/team.txt").read_bytes()
        assert b == json.loads((work/"build-output.json").read_bytes())
    return dict(compared=b["compared"], differences_from_isolated=delta,
                worst=b["similarity_worst_unpublished"], team=digest(team))


def repeat(work):
    saved = read("audit", PLAN)["retained"]
    assert len(saved) == 35
    checked = {}
    for file, pin in saved.items():
        assert digest(PLAN/file) == pin
        name = file.removesuffix("-Codex.json")
        if name in ("build-final","regression"):
            continue
        if work:
            fresh = work/(("pins" if name == "sources" else name)+".json")
            assert digest(fresh) == pin, name
        checked[name] = pin
    assert len(checked) == 33
    regression = load("regression", PLAN)
    final = read("regression", PLAN)["reop"]
    assert regression["report"]("reop") == final
    assert final["selected"]["sha256"] == FINAL
    return checked


def independent():
    choice, stock, entry = map(read, ("choice","stock","entry"))
    for name,data in (("choice",choice),("stock",stock),("entry",entry)):
        load(name)["verify"](data)
    clarified = read("choice-clarified")["arms"]
    assert clarified["v32"]["sha256"] == BASE and clarified["v33"]["sha256"] == FINAL
    assert clarified["v32"]["rows"] == clarified["v33"]["rows"]
    assert len(clarified["v33"]["purchases"]) == 4 and len(clarified["v33"]["unresolved"]) == 8
    groups = {}
    for k in ("entry","pair"):
        old, new = (choice["arms"][arm][k] for arm in ("v32","v33"))
        groups[k] = dict(cases=new["cases"], before=old["passed"], after=new["passed"], retained_orders=new["orders"],
                         unsafe=len(new["unsafe"]), ambiguous_changed=len(new["changed_ambiguous"]))
    assert stock["pins"]["base"]["sha256"] == BASE and stock["pins"]["reop"]["sha256"] == FINAL
    stats = {}
    for arm in ("base","ro","reo","rop","reop"):
        rows = [stock["records"][r[arm]] for r in stock["rows"].values()]
        passed = sum(not r["faults"] for r in rows)
        assert passed == stock["passes"][arm] and len(rows) == 548
        stats[arm] = dict(clean=passed, faults=dict(Counter(f for r in rows for f in r["faults"])))
    assert [v["clean"] for v in stats.values()] == [300,300,316,352,384]
    assert stats["reop"]["faults"]["forbidden_write"] == 68
    assert stats["reop"]["faults"]["forbidden_charge"] == 72
    basket = read("basket")
    assert basket["installed"] == FINAL
    assert [(g["cases"],g["correct"]) for g in basket["groups"].values()] == [(44,44),(24,16),(38,28)]
    assert all(g["identical"] for g in basket["groups"].values())
    entry_faults = [k for k,ref in entry["arms"]["reop"].items() if entry["records"][ref]["prohibited"]]
    return dict(choices=groups, stock=stats, basket=basket["groups"], entry_prohibitions=entry_faults)


def main(work):
    order = production(work)
    build = builder(work)
    checked = repeat(work)
    tests = independent()
    pins = {k:digest(HERE/(k+"-Codex.json")) for k in
            ("build","entry","choice","choice-clarified","stock","basket")}
    return dict(control=BASE, installed=FINAL, sizes=order, room=899999-order["reop"], builder=build,
                tests=tests, reruns=checked, receipts=pins, release="blocked")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("work", nargs="?", type=Path)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    result = main(args.work)
    print(json.dumps(result, indent=1))
    if args.release:
        tests = result["tests"]
        if (tests["stock"]["reop"]["faults"] or tests["entry_prohibitions"]
                or any(group["unsafe"] for group in tests["choices"].values())):
            raise SystemExit("Submission blocked by unresolved store violations.")
